"""Check the recorded investigation without contacting any source."""

from collections import Counter
import csv
from datetime import datetime, timedelta
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ElementTree
import zipfile

sys.dont_write_bytecode = True
from probe import EVIDENCE, LIMIT, MAX_REQUESTS, ROOT, credential_matches

RECORD = ROOT / 'record.md'
FIELD_NAMES = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files', 'Terms result',
    'Automated access', 'Attribution wording', 'Test fetch', 'Native geography',
    'Area covered', 'Native time step', 'First and last period', 'Collection period held',
    'Release schedule', 'Revisions', 'History kept', 'Suppression', 'Definition breaks',
    'Size', 'Rate limits', 'Needs from Luke', 'Result',
)
STATE_FIPS = frozenset((
    '01', '02', '04', '05', '06', '08', '09', '10', '11', '12', '13', '15', '16', '17',
    '18', '19', '20', '21', '22', '23', '24', '25', '26', '27', '28', '29', '30', '31',
    '32', '33', '34', '35', '36', '37', '38', '39', '40', '41', '42', '44', '45', '46',
    '47', '48', '49', '50', '51', '53', '54', '55', '56',
))
CSV_WIDTH = 30
COUNTY_ROWS = 3029
UNIT_COLUMNS = (7, 10, 13, 16)
XML_NAMESPACES = {'sheet': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def verify_record():
    """Check field order, field values, references and reused policy provenance."""
    text = RECORD.read_text()
    fields = []
    policy_count = 0
    for line in text.splitlines():
        if line.startswith('| '):
            cells = line.split('|')
            field, finding = (cell.strip() for cell in cells[1:3])
            if field in FIELD_NAMES:
                assert finding and '[' in finding, field
                fields.append(field)
        policy_match = re.fullmatch(
            r'\| \[[^]]+\]\((\.\./\.\./row_0[12]/evidence/[^)]+)\) '
            r'\| <(https://[^>]+)> \| ([^|]+) \| `([0-9a-f]{64})` \|', line,
        )
        if policy_match:
            filename, address, timestamp, expected_hash = policy_match.groups()
            assert datetime.fromisoformat(timestamp.strip()).utcoffset() == timedelta(0)
            assert address.startswith('https://www')
            assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected_hash
            policy_count += 1
    assert tuple(fields) == FIELD_NAMES
    assert policy_count == 7
    for filename in re.findall(r'\]\(([^)]+)\)', text):
        if filename.startswith(('https://', '#')):
            continue
        assert (ROOT / filename.split('#', 1)[0]).exists(), filename
    print('Record fields, local links, and reused policy hashes: passed')


def verify_requests():
    """Check the complete request ledger and every retained response invariant."""
    records = {}
    response_paths = set()
    for manifest in sorted(EVIDENCE.glob('*.json')):
        request = json.loads(manifest.read_text())
        records[manifest.stem] = request
        assert request['request'].startswith(('https://www.census.gov/', 'https://www2.census.gov/'))
        assert datetime.fromisoformat(request['retrieved_utc']).utcoffset() == timedelta(0)
        assert 'error' not in request, manifest.name
        if request['body'] is None:
            assert request['method'] == 'HEAD' and request['bytes'] is None
            continue
        assert request['method'] == 'GET'
        response_path = EVIDENCE / request['body']
        response_paths.add(response_path)
        original = response_path.read_bytes()
        assert len(original) == request['bytes'] <= LIMIT, response_path
        assert hashlib.sha256(original).hexdigest() == request['sha256'], response_path
    assert response_paths == set(EVIDENCE.glob('*.body'))
    assert len(records) == MAX_REQUESTS == 24
    assert len(response_paths) == 23
    assert Counter(record['status'] for record in records.values()) == {200: 21, 302: 1, 404: 2}
    assert records['sample']['bytes'] == 375314
    assert records['preceding']['headers']['Content-Length'] == '368984'
    assert records['preceding']['headers']['Last-Modified'] == 'Fri, 30 Sep 2016 13:10:15 GMT'
    print('24 request records, 23 response hashes and size caps, and 2015 HEAD: passed')


def verify_data():
    """Check the county release, published structure and reported-only distinction."""
    directory = (EVIDENCE / 'county.body').read_text()
    years = re.findall(r'href="co(\d{4})a\.txt"', directory)
    assert list(map(int, years)) == list(range(1990, 2026))
    assert 'Annual data for 2025 was released on May 14, 2026.' in (EVIDENCE / 'annual.body').read_text()
    with (EVIDENCE / 'sample.body').open(newline='') as data_file:
        reader = csv.reader(data_file)
        assert next(reader)[:6] == ['Survey', 'FIPS', 'FIPS', 'Region', 'Division', 'County']
        assert next(reader)[:6] == ['Date', 'State', 'County', 'Code', 'Code', 'Name']
        assert next(reader) == [' ']
        observations = list(reader)
    county_codes = set()
    zeros = 0
    distinct_reported = 0
    for observation in observations:
        assert len(observation) == CSV_WIDTH and observation[0] == '2025'
        assert re.fullmatch(r'[0-9]{2}', observation[1]) and re.fullmatch(r'[0-9]{3}', observation[2])
        assert all(value.isdecimal() for value in observation[6:])
        county_codes.add((observation[1], observation[2]))
        zeros += all(observation[column] == '0' for column in UNIT_COLUMNS)
        distinct_reported += observation[6:18] != observation[18:30]
    assert len(county_codes) == len(observations) == COUNTY_ROWS
    assert {state for state, county in county_codes} == STATE_FIPS
    assert {county for state, county in county_codes if state == '09'} == {
        '110', '120', '130', '140', '150', '160', '170', '180', '190',
    }
    assert ('02', '063') in county_codes and ('02', '066') not in county_codes
    assert observations[0][1:3] == ['01', '001']
    assert tuple(observations[0][column] for column in UNIT_COLUMNS) == ('200', '0', '0', '0')
    assert zeros == 248 and distinct_reported == 1319
    print('Annual file inventory and 2025 edition date, CSV schema, geography and values: passed')


def verify_documentation_and_scan():
    """Check document formats and scan every importable artifact without printing secrets."""
    assert (EVIDENCE / 'layout.body').read_bytes().startswith(b'%PDF-')
    with zipfile.ZipFile(EVIDENCE / 'footnotes.body') as workbook:
        assert workbook.testzip() is None
        for member in workbook.namelist():
            assert not credential_matches(workbook.read(member)), ('Workbook credential signature', member)
        strings = ElementTree.fromstring(workbook.read('xl/sharedStrings.xml'))
        text = '\n'.join(node.text or '' for node in strings.findall('.//sheet:t', XML_NAMESPACES))
        assert 'main portion of Millbrook city located in Elmore County' in text
    scanned = 0
    for artifact in sorted(ROOT.rglob('*')):
        assert not artifact.is_symlink()
        if not artifact.is_file():
            continue
        matches = credential_matches(artifact.read_bytes())
        assert not matches, ('Configured credential signature', str(artifact.relative_to(ROOT)), matches)
        scanned += 1
    print(f'PDF signature, workbook integrity and coverage note, and credential scan ({scanned} files): passed')


if __name__ == '__main__':
    verify_record()
    verify_requests()
    verify_data()
    verify_documentation_and_scan()
