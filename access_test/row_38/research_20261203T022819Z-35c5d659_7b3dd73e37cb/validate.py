"""Verify row 38 release listings, published response bytes, and record fields offline."""
from collections import Counter
import csv
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile

from probe import AGENT, EVIDENCE, HOSTS, LIMIT, OMITTED_HEADERS, SECRET_PATTERN

ARTIFACT = EVIDENCE.parent
RECORD = ARTIFACT / 'record.md'
REQUIRED_FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
    'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
    'Native geography', 'Area covered', 'Native time step', 'First and last period',
    'Collection period held', 'Release schedule', 'Revisions', 'History kept',
    'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result',
)
ISLAND_COUNTS = {'60': 261, '66': 1223, '69': 448, '72': 14182, '78': 839}
COUNTY_COUNTS = {'60': 3, '66': 19, '69': 3, '72': 79, '78': 4}
COLUMN_NAMES = ('fipstate,fipscty,naics,emp_nf,emp,qp1_nf,qp1,ap_nf,ap,est,n<5,n5_9,'
                'n10_19,n20_49,n50_99,n100_249,n250_499,n500_999,n1000,n1000_1,'
                'n1000_2,n1000_3,n1000_4').split(',')


def verify_files():
    """Reconcile request count, statuses, provenance, and unchanged retained bodies."""
    status_counts = Counter()
    body_count = 0
    for path in sorted(EVIDENCE.glob('*.json')):
        request = json.loads(path.read_text())
        status_counts[request['status']] += 1
        assert any(request['url'].startswith(f'https://{host}/') for host in HOSTS)
        assert datetime.fromisoformat(request['utc']).utcoffset().total_seconds() == 0
        assert request['user_agent'] == AGENT
        assert not request.get('error'), path.name
        assert not (OMITTED_HEADERS & {key.lower() for key in request['headers']})
        if request['method'] == 'GET':
            body = (EVIDENCE / request['body']).read_bytes()
            assert len(body) == request['bytes'] <= LIMIT
            assert hashlib.sha256(body).hexdigest() == request['sha256']
            body_count += 1
        else:
            assert request['method'] == 'HEAD'
            assert 'body' not in request
            assert request['headers']['Content-Type'] == 'application/zip'
            assert request['headers']['Content-Length'] == '12919520'
            assert int(request['headers']['Content-Length']) > LIMIT
    assert status_counts == {200: 22, 301: 1, 404: 1}
    assert body_count == 23
    print('PASS: 24 request records; 23 body hashes and limits; 1 county ZIP header.')


def verify_record():
    """Check field completeness and reused policy provenance."""
    text = RECORD.read_text()
    field_table = text.split('\n## ', maxsplit=1)[0]
    rows = re.findall(r'^\| ([^|]+?) \| ([^\n]+) \|$', field_table, re.M)
    assert tuple(name for name, value in rows if name != 'Field') == REQUIRED_FIELDS
    assert all(value.strip() for name, value in rows if name != 'Field')
    assert all(re.search(r'\[[^\]]+\]|https://', value) for name, value in rows if name != 'Field')
    policy_table = text.split('## Policy and robots evidence')[1].split('## Release inventory')[0]
    policies = re.findall(r'^\| \[[^\]]+\]\(([^\)]+)\) \| <([^>]+)> \| ([^|]+) \| `([a-f0-9]{64})` \|$', policy_table, re.M)
    assert len(policies) == 8
    for relative, address, time, expected_hash in policies:
        assert address.startswith('https://')
        assert datetime.fromisoformat(time.strip()).utcoffset().total_seconds() == 0
        assert hashlib.sha256((ARTIFACT / relative).read_bytes()).hexdigest() == expected_hash
    print('PASS: 24 nonempty cited fields and 8 reused terms and robots hashes with provenance.')


def verify_inventory():
    """Check the archive year range and both county filenames in inspected editions."""
    listing = (EVIDENCE / 'directory.html').read_text()
    assert re.findall(r'href="([0-9]{4})/"', listing) == list(map(str, range(1986, 2024)))
    for year in range(2014, 2024):
        listing = (EVIDENCE / f'{year}-directory.html').read_text()
        assert f'href="cbp{year % 100:02d}co.zip"' in listing
        assert f'href="cbp{year % 100:02d}pr_ia_co.zip"' in listing
    assert 'June 26, 2025' in (EVIDENCE / 'current.html').read_text()
    print('PASS: 38 annual directories; paired county filenames in 10 inspected editions; 2023 edition date.')


def verify_sample():
    """Check the original county-equivalent ZIP and its published string fields."""
    with ZipFile(EVIDENCE / 'cbp23pr_ia_co.zip') as archive:
        assert archive.namelist() == ['cbp23pr_ia_co.txt']
        assert archive.testzip() is None
        raw_text = archive.read(archive.namelist()[0])
    assert not SECRET_PATTERN.search(raw_text)
    reader = csv.DictReader(io.StringIO(raw_text.decode('ascii')))
    assert reader.fieldnames == COLUMN_NAMES
    rows = list(reader)
    assert len(rows) == 16953
    assert all(len(row['fipstate']) == 2 and len(row['fipscty']) == 3 and len(row['naics']) == 6 for row in rows)
    assert len({(row['fipstate'], row['fipscty'], row['naics']) for row in rows}) == len(rows)
    assert Counter(row['fipstate'] for row in rows) == ISLAND_COUNTS
    geography = {(row['fipstate'], row['fipscty']) for row in rows}
    assert Counter(state for state, county in geography) == COUNTY_COUNTS
    for column in ('emp_nf', 'qp1_nf', 'ap_nf'):
        assert {row[column] for row in rows} == {'G', 'H', 'J'}
    assert sum(row['n<5'] == 'N' for row in rows) == 6243
    assert min(int(row['est']) for row in rows) == 3
    sample = rows[0]
    assert (sample['fipstate'], sample['fipscty'], sample['naics'], sample['est'], sample['emp'], sample['emp_nf']) == ('60', '010', '------', '86', '3334', 'G')
    print('PASS: ZIP integrity, 23 fields, 16,953 unique rows, five jurisdictions, format and flag checks.')


def scan_artifacts():
    """Scan all public evidence bytes and programs before integration."""
    for path in ARTIFACT.rglob('*'):
        if path.is_file():
            assert not SECRET_PATTERN.search(path.read_bytes()), path.name
    print('PASS: no configured credential-pattern findings in source artifacts.')


if __name__ == '__main__':
    verify_files()
    verify_record()
    verify_inventory()
    verify_sample()
    scan_artifacts()
