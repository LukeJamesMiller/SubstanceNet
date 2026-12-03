"""Validate saved HTTP evidence and summarize the unchanged HRSA workbook."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile
import xml.etree.ElementTree as ElementTree
from probe import ROOT, LIMIT, MARKER, CREDENTIAL, ASSIGNED_CREDENTIAL, FORM_TOKEN, scan

WORKBOOK = 'workbook-test'
CODEBOOK = 'sites-codebook'
SPREADSHEET = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
COLUMNS = {'A': 'Health Center Type', 'D': 'BPHC Assigned Number',
           'F': 'Site Address', 'G': 'Site City', 'H': 'Site State Abbreviation',
           'I': 'Site Postal Code', 'N': 'Health Center Service Delivery Site Location Setting Description',
           'P': 'Site Status Description', 'AN': 'State and County Federal Information Processing Standard Code',
           'BC': 'Data Warehouse Record Create Date'}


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


def check_terms(details):
    """Verify the product notice and the distinct scope of the catalog evidence."""
    access_root = ROOT.parents[1]
    candidates = list((access_root / 'row_27').glob('research_*/requests/download-index.json'))
    assert len(candidates) == 1
    index_sidecar = candidates[0]
    index_details = json.loads(index_sidecar.read_bytes())
    assert index_details['address'] == 'https://data.hrsa.gov/data/download'
    index_body = (index_sidecar.parents[1] / index_details['body_path']).read_bytes()
    assert digest(index_body) == index_details['sanitized_sha256']
    section = index_body.split(b'id="terms-modal-6-0-desc">', 1)[1].split(b'id="accordion-7"', 1)[0]
    assert b'Data Published by:</span> HRSA, Bureau of Primary Health Care (BPHC)' in section
    assert b'Usage limitations:</span> None' in section
    for extension in (b'xlsx', b'csv'):
        assert b'href="/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites.' + extension + b'"' in section
    catalog = json.loads((ROOT / details['hhs-sites']['body_path']).read_bytes())
    expected_ids = {'5apm-7p5d', 'b9j7-b9an'}
    found_ids = set()
    for result in catalog['results']:
        product_id = result['resource']['id']
        if product_id not in expected_ids:
            continue
        assert {field['key']: field['value'] for field in result['classification']['domain_metadata']}['Common-Core_License'] == 'https://opendatacommons.org/licenses/odbl/1.0/'
        found_ids.add(product_id)
    assert found_ids == expected_ids
    print('Verified exact product usage notice and both linked file names; verified locator and warehouse catalog license declarations.')


def read_xlsx(label, details, private_values):
    """Verify the XLSX ZIP CRCs and screen all members before interpreting them."""
    path = ROOT / details[label]['body_path']
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        for name in archive.namelist():
            content = archive.read(name)
            assert scan(content) == 0 and all(value not in content for value in private_values), f'Credential indicator in {label}:{name}'
        strings_xml = archive.read('xl/sharedStrings.xml')
        sheets = ElementTree.fromstring(archive.read('xl/workbook.xml')).find(SPREADSHEET + 'sheets')
        assert sheets is not None and len(sheets) == 2
        sheet = ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
    strings = []
    for item in ElementTree.fromstring(strings_xml):
        strings.append(''.join(node.text or '' for node in item.iter(SPREADSHEET + 't')))
    print(f'{label}: valid XLSX; two sheets; all internal ZIP member credential checks passed.')
    return sheet, strings


def get_cells(row, strings):
    """Read column references and exact published OOXML text for selected workbook checks."""
    cells = {}
    for cell in row:
        reference = cell.attrib['r']
        column = re.sub(r'\d+$', '', reference)
        value = cell.findtext(SPREADSHEET + 'v', '')
        if cell.get('t') == 's':
            value = strings[int(value)]
        cells[column] = value
    return cells


def check_workbook(details, private_values):
    """Assert the released fields, counts, types, observed areas and time labels."""
    assert details[WORKBOOK]['bytes'] == int(details['workbook-headers']['Content-Length'])
    assert int(details['csv-headers']['Content-Length']) > LIMIT
    sheet, strings = read_xlsx(WORKBOOK, details, private_values)
    contents = sheet.find(SPREADSHEET + 'sheetData')
    header = get_cells(contents[0], strings)
    assert len(header) == 55 and len(contents) == 18385
    for column, name in COLUMNS.items():
        assert header[column] == name
    states_by_type = {}
    snapshots = Counter()
    statuses = Counter()
    site_ids = Counter()
    county_code_lengths = Counter()
    for row in list(contents)[1:]:
        cells = get_cells(row, strings)
        states_by_type.setdefault(cells['A'], Counter())[cells.get('H', '')] += 1
        snapshots[cells.get('BC', '')] += 1
        statuses[cells.get('P', '')] += 1
        site_ids[cells.get('D', '')] += 1
        county_code_lengths[len(cells.get('AN', ''))] += 1
    assert len(states_by_type) == 2 and '' not in site_ids
    print(f'{len(contents)-1} data rows by {len(header)} columns; {len(site_ids)} distinct nonblank site IDs.')
    for center_type, states in sorted(states_by_type.items()):
        print(f'{center_type}: {states.total()} records, {len(states)} state/territory codes: {dict(sorted(states.items()))}')
    print('Snapshot labels:', dict(snapshots))
    print('Site statuses:', dict(statuses))
    print('Published county code lengths:', dict(county_code_lengths))
    read_xlsx(CODEBOOK, details, private_values)


if __name__ == '__main__':
    # Validate files and derive only check metrics, never a replacement workbook.
    request_details, quarantined_values = check_requests()
    check_terms(request_details)
    check_workbook(request_details, quarantined_values)
