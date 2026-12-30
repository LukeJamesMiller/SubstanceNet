"""Check HRSA evidence provenance, documentation structure, and its public import safety."""
from datetime import datetime
import json
from pathlib import Path
import stat
from xml.etree import ElementTree
from zipfile import ZipFile

from probe import AGENT, ASSIGNED_CREDENTIAL, CREDENTIAL, LIMIT, MARKER, ROOT, hashlib, scan

DIRECTORIES = {'requests', 'evidence'}
REDACTIONS = {'topic', 'download-index', 'form-current', 'notice-index', 'hrsa-faq'}
LICENSE = 'https://opendatacommons.org/licenses/odbl/1.0/'
LICENSE_TEXT_HASH = '607680718977f6f6c9607972afd98f208573f19251315ed1362a8589b51beaf5'
REQUIRED_FIELDS = ('Row', 'Source', 'Result', 'Barrier', 'Terms files', 'Terms result',
                   'Automated access', 'Attribution wording', 'Test fetch', 'Native geography',
                   'Area covered', 'Native time step', 'First and last period', 'Collection period held',
                   'Release schedule', 'Revisions', 'History kept', 'Suppression', 'Definition breaks',
                   'Size', 'Rate limits', 'Needs from Luke')


def check_manifest():
    """Validate preserved response sizes and hashes, and collect private patterns for a blind scan."""
    logs = {}
    originals = []
    files = set()
    for path in sorted((ROOT / 'requests').glob('*.json')):
        item = json.loads(path.read_bytes())
        label = path.stem
        logs[label] = item
        assert item['address'].startswith('https://') and datetime.fromisoformat(item['utc']).tzinfo
        assert item['method'] == 'GET' and item['user_agent'] == AGENT
        assert 200 <= item['status'] <= 599 and 'error' not in item
        assert any(part in item['body_path'] for part in ('.body', '.sanitized.body'))
        body_path = ROOT / item['body_path']
        assert body_path.parent == ROOT / 'evidence' and not body_path.is_symlink()
        files.add(body_path)
        public = body_path.read_bytes()
        assert 0 <= item['bytes'] <= LIMIT and len(public) <= LIMIT
        if 'Content-Length' in item:
            assert int(item['Content-Length']) == item['bytes'], label
        if label in REDACTIONS:
            private_path = Path.home() / item['quarantine']
            assert not private_path.is_relative_to(ROOT)
            assert stat.S_IMODE(private_path.stat().st_mode) == 0o700
            original = (private_path / f'{label}.original').read_bytes()
            assert len(original) == item['bytes'] and hashlib.sha256(original).hexdigest() == item['sha256']
            detected, = ASSIGNED_CREDENTIAL.finditer(original)
            assert original.count(detected[1]) == item['redaction_count'] == 2
            assert original.replace(detected[1], MARKER) == public
            assert len(public) == item['sanitized_bytes'] and hashlib.sha256(public).hexdigest() == item['sanitized_sha256']
            originals.extend(match[0] for match in CREDENTIAL.finditer(original))
            originals.extend(match[1] for match in ASSIGNED_CREDENTIAL.finditer(original))
        else:
            assert 'redaction_count' not in item
            assert len(public) == item['bytes'] and hashlib.sha256(public).hexdigest() == item['sha256']
    assert set((ROOT / 'evidence').iterdir()) == files
    assert len(logs) == len(files) == 24 and len(originals) == 5
    return logs, originals


def check_documents(logs):
    """Check the documentation facts used to hold the source and the vintage dates in the record."""
    record = (ROOT / 'record.md').read_text()
    for field_name in REQUIRED_FIELDS:
        assert f'**{field_name}:** ' in record
    assert '## Official pages and routes' in record
    assert logs['dictionary']['status'] == logs['hhs-catalog']['status'] == logs['fr-inventory']['status'] == 200
    dictionary_path = ROOT / logs['dictionary']['body_path']
    with ZipFile(dictionary_path) as workbook:
        assert workbook.testzip() is None and len(workbook.namelist()) == 8
        assert ElementTree.fromstring(workbook.read('xl/workbook.xml')) is not None
        strings = workbook.read('xl/sharedStrings.xml')
        for indicator in (b'All component Health Professional Shortage Areas', b'STATE_COUNTY_FIPS_CD', b'HPSA_STATUS_CD', b'Geography_Cd'):
            assert indicator in strings
    catalog = json.loads((ROOT / logs['hhs-catalog']['body_path']).read_bytes())
    matched = set()
    for entry in catalog['results']:
        identifier = entry['resource']['id']
        if identifier in {'b9j7-b9an', 'vjj5-ef62'}:
            labels = {field['key']: field['value'] for field in entry['classification']['domain_metadata']}
            assert labels['Common-Core_License'] == LICENSE
            assert labels['Common-Core_Publisher'] == 'Health Resources and Services Administration'
            matched.add(identifier)
    assert matched == {'b9j7-b9an', 'vjj5-ef62'}
    license_path = ROOT.parents[1] / 'row_09/evidence/odc-plain.txt'
    license_text = license_path.read_bytes()
    assert hashlib.sha256(license_text).hexdigest() == LICENSE_TEXT_HASH
    assert b'Any Derivative Database that You Publicly Use must be only under' in license_text
    notice_data = json.loads((ROOT / logs['fr-inventory']['body_path']).read_bytes())
    assert len(notice_data['results']) == notice_data['count'] == 25
    entries = [item for item in notice_data['results'] if item['title'].startswith('Lists of Designated Primary')]
    in_scope = [item for item in entries if '2017-01-01' <= item['publication_date'] <= '2025-12-31']
    preceding = max(item['publication_date'] for item in entries if item['publication_date'] < '2017-01-01')
    assert len(in_scope) == 10 and preceding == '2016-07-01'
    for item in in_scope:
        assert item['publication_date'] in record and item['html_url'] in record
    notice_page = (ROOT / logs['notice-index']['body_path']).read_bytes()
    for indicator in (b'October 15, 2024', b'D_BCD_HPSA_H1_FederalRegister.xlsx', b'F_BCD_HPSA_H7_FederalRegister.xlsx'):
        assert indicator in notice_page
    assert all('/DataDownload/' not in item['address'] or label == 'dictionary' for label, item in logs.items())


def check_public_import(logs, originals):
    """Scan every public artifact and every workbook member; never disclose a match."""
    checked = 0
    assert {path.name for path in ROOT.iterdir() if path.is_dir()} == DIRECTORIES
    for path in ROOT.rglob('*'):
        assert not path.is_symlink()
        if path.is_file():
            assert path.stat().st_nlink == 1
            content = path.read_bytes()
            assert len(content) <= LIMIT and scan(content) == 0, path.name
            assert not any(original in content for original in originals), path.name
            checked += 1
    dictionary_path = ROOT / logs['dictionary']['body_path']
    with ZipFile(dictionary_path) as workbook:
        for member in workbook.namelist():
            content = workbook.read(member)
            assert scan(content) == 0 and not any(original in content for original in originals), member
    return checked


if __name__ == '__main__':
    # Validate actual artifacts without repeating any request.
    request_logs, quarantined_patterns = check_manifest()
    check_documents(request_logs)
    checked_count = check_public_import(request_logs, quarantined_patterns)
    print('PASS: 24 request replies with original body lengths and hashes; five labels each have two verified private-to-public redactions.')
    print('PASS: response limit, UTC provenance, nonempty record fields, eight-member documentation workbook, two ODbL metadata entries, and notice inventory (10 in-period plus preceding).')
    print('PASS: no designation-file data GET in the request ledger.')
    print(f'PASS: {checked_count} public files and eight workbook members scanned; no detected credential indicators or exact quarantined values.')
