"""Validate the HRSA Area Health Resources Files access evidence."""
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import ZipFile, is_zipfile
from xml.etree import ElementTree
from probe import ROOT, LIMIT, MARKER, CREDENTIAL, ASSIGNED_CREDENTIAL, FORM_TOKEN, scan

WORD = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
OLD_CLAUSE = b'Reproduction for re-use or resale is not authorized without the expressed permission of the Bureau.'
NEW_CLAUSE = 'Reproduction for reuse or resale is not authorized without the expressed permission of the Bureau.'
DUA_CLAUSE = b'The AHRF data are subject to copyright restrictions and may not be reproduced or redistributed without the prior consent of the copyright owner(s).'
MONTHS = ('July 2016', 'July 2017', 'July 2018', 'July 2019', 'July 2020', 'July 2021', 'July 2022', 'July 2023', 'July 2024', 'August 2025')
HEADERS = {'county-2015-2016-headers': 104642310, 'county-2017-2018-headers': 104916860, 'county-sas-headers': 16249169}


def digest(content):
    """Give the SHA-256 digest of the exact bytes."""
    return hashlib.sha256(content).hexdigest()


def check_requests():
    """Check sizes, original and sanitized hashes, and absence of all private values."""
    details_by_name = {}
    private_values = set()
    body_count = 0
    redaction_count = 0
    for sidecar in sorted((ROOT / 'requests').glob('*.json')):
        details = json.loads(sidecar.read_bytes())
        assert details['address'].startswith('https://') and details['utc']
        assert 'status' in details or 'error' in details
        details_by_name[sidecar.stem] = details
        if 'body_path' not in details:
            continue
        body_count += 1
        public = (ROOT / details['body_path']).read_bytes()
        assert len(public) <= LIMIT and details['bytes'] <= LIMIT
        if 'quarantine' not in details:
            assert len(public) == details['bytes'] and digest(public) == details['sha256']
            continue
        quarantine = Path.home() / details['quarantine']
        assert quarantine.stat().st_mode & 0o077 == 0
        original = (quarantine / f'{sidecar.stem}.original').read_bytes()
        assert len(original) == details['bytes'] and digest(original) == details['sha256']
        assert len(public) == details['sanitized_bytes'] and digest(public) == details['sanitized_sha256']
        values = {matched[0] for matched in CREDENTIAL.finditer(original)}
        values.update(matched[1] for matched in ASSIGNED_CREDENTIAL.finditer(original))
        values.update(matched[1] for matched in FORM_TOKEN.finditer(original))
        private_values.update(values)
        reproduced = original
        expected_redactions = 0
        for value in sorted(values, key=len, reverse=True):
            expected_redactions += reproduced.count(value)
            reproduced = reproduced.replace(value, MARKER)
        assert public == reproduced
        assert expected_redactions == details['redaction_count']
        redaction_count += expected_redactions
        print(f'{sidecar.stem}: {expected_redactions} verified credential-value redactions.')
    for path in ROOT.rglob('*'):
        if not path.is_file():
            continue
        content = path.read_bytes()
        assert scan(content) == 0, f'Credential pattern in {path.name}'
        assert all(value not in content for value in private_values), f'Quarantined credential in {path.name}'
    print(f'{len(details_by_name)} request records, {body_count} saved bodies, {redaction_count} redactions; provenance, size, and public artifact credential checks passed.')
    return details_by_name, private_values


def screen_archive(data, private_values, level=0):
    """Check CRCs and inspect nested ZIP payloads without extracting files."""
    assert level < 4
    assert not scan(data)
    assert all(value not in data for value in private_values)
    if not is_zipfile(BytesIO(data)):
        return
    with ZipFile(BytesIO(data)) as archive:
        assert archive.testzip() is None
        for member in archive.infolist():
            assert not scan(member.filename.encode())
            screen_archive(archive.read(member), private_values, level + 1)


def word_paragraphs(data):
    """Read exact visible text paragraphs from the OOXML document."""
    with ZipFile(BytesIO(data)) as archive:
        document = ElementTree.fromstring(archive.read('word/document.xml'))
    return [''.join(text.text or '' for text in paragraph.iter(WORD + 't'))
            for paragraph in document.iter(WORD + 'p')]


def check_guides(details, private_values):
    """Check each edition's dated county guide, wording and untouched ZIP."""
    for year, month in enumerate(MONTHS, start=2015):
        edition = f'{year}-{year + 1}'
        request = details[f'county-{edition}-guide']
        assert request['status'] == 200
        data = (ROOT / request['body_path']).read_bytes()
        screen_archive(data, private_values)
        with ZipFile(BytesIO(data)) as archive:
            guides = []
            agreements = []
            for name in archive.namelist():
                filename = Path(name).name
                if filename.endswith(('.doc', '.docx')) and not filename.startswith('~$'):
                    if 'DUA' in filename:
                        agreements.append(archive.read(name))
                    else:
                        guides.append((filename, archive.read(name)))
            assert guides
            for filename, content in guides:
                if filename.endswith('.doc'):
                    assert month.encode() in content and OLD_CLAUSE in content
                else:
                    paragraphs = word_paragraphs(content)
                    assert month in paragraphs[:35]
                    clause = NEW_CLAUSE if year == 2024 else OLD_CLAUSE.decode()
                    assert any(clause in paragraph for paragraph in paragraphs)
            assert len(agreements) == (2 if year == 2022 else int(year < 2019))
            assert all(DUA_CLAUSE in agreement for agreement in agreements)
        print(f'{edition}, guide dated {month}: ZIP and redistribution wording verified; {len(agreements)} separate agreement files.')


def check_routes(details):
    """Verify the bounded header tests, product notice, and catalog scope."""
    expected_count = 21
    assert len(details) == expected_count
    index_path, = ROOT.parents[1].glob('row_27/research_*/requests/download-index.json')
    index_record = json.loads(index_path.read_bytes())
    index = (index_path.parents[1] / index_record['body_path']).read_bytes()
    assert digest(index) == index_record['sanitized_sha256']
    for section in (b'0-0', b'0-1'):
        modal = index.split(b'id="terms-modal-' + section + b'-desc">', 1)[1].split(b'</div>', 1)[0]
        assert b'Usage limitations:</span> None' in modal
    for label, length in HEADERS.items():
        response = details[label]
        assert response['method'] == 'HEAD' and response['status'] == 200
        assert int(response['Content-Length']) == length > LIMIT
        assert 'body_path' not in response and 'bytes' not in response
        assert response['address'].removeprefix('https://data.hrsa.gov').encode() in index
    assert details['program-topic']['status'] == 403
    assert details['portal-topic']['status'] == 307
    assert details['portal-topic']['Location'] == details['official-topic']['address']
    official_topic = (ROOT / details['official-topic']['body_path']).read_bytes()
    assert b'Usage limitations:</span> None' in official_topic
    catalog = json.loads((ROOT / details['catalog']['body_path']).read_bytes())
    warehouse, = [result for result in catalog['results'] if result['resource']['id'] == 'b9j7-b9an']
    fields = {field['key']: field['value'] for field in warehouse['classification']['domain_metadata']}
    assert fields['Common-Core_License'] == 'https://opendatacommons.org/licenses/odbl/1.0/'
    print('Index and topic wording, warehouse license scope, three header-only tests, redirect and HTTP 403 verified.')


if __name__ == '__main__':
    # Validate original source documentation and actual test outcomes, not numerical holdings.
    requests, private_credentials = check_requests()
    check_routes(requests)
    check_guides(requests, private_credentials)
    print('No county numerical response was downloaded. No numerical shape or coverage check ran.')
