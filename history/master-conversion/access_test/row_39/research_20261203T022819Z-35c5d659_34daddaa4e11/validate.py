"""Validate row 39 evidence without contacting the source."""

from collections import Counter
import csv
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
ROW_37 = ROOT.parents[1] / 'row_37' / 'research_20261203T022819Z-35c5d659_232b291b8bc1' / 'evidence'
MAX_BYTES = 10_000_000
EXPECTED_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
FIELDS = ('Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files', 'Terms result',
          'Automated access', 'Attribution wording', 'Test fetch', 'Native geography', 'Area covered',
          'Native time step', 'First and last period', 'Collection period held', 'Release schedule',
          'Revisions', 'History kept', 'Suppression', 'Definition breaks', 'Size', 'Rate limits',
          'Needs from Luke', 'Result')
YEARS = list(range(2023, 1996, -1)) + [1995, 1993, 1989]
HEAD_LENGTHS = {'cntysnap-xls-head': 900096, 'treemap-2016-head': 1000358,
                'treemap-2017-head': 1000245, 'treemap-2022-head': 700203,
                'treemap-2023-head': 700176}
SECRET_PATTERNS = {
    'Mapbox token': rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}',
    'GitHub token': rb'\b(?:gh[pours]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})',
    'Private key': rb'-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----',
    'AWS access-key ID': rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
}


def sha256(path):
    """Return the SHA-256 of an unchanged evidence file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_time(timestamp):
    """Reject timestamps without a UTC offset."""
    assert datetime.fromisoformat(timestamp).utcoffset() == timedelta(0)


def validate_requests():
    """Check actual requests, saved reply bytes and recorded header replies."""
    requests = []
    for request_path in sorted(EVIDENCE.glob('*.json')):
        request = json.loads(request_path.read_text())
        assert request['user_agent'] == EXPECTED_AGENT
        assert request['address'].startswith(('https://www.census.gov/', 'https://www2.census.gov/'))
        validate_time(request['utc'])
        assert 'error' not in request
        if request['method'] == 'GET':
            body_path = EVIDENCE / request['saved']
            assert request_path.name == f'{body_path.name}.json'
            assert body_path.stat().st_size == request['bytes'] <= MAX_BYTES
            assert sha256(body_path) == request['sha256']
            assert request['status'] == 200 or request['location'] and request['status'] == 301
        else:
            assert request['method'] == 'HEAD' and request['status'] == 200
            assert 'saved' not in request
            assert int(request['content-length']) == HEAD_LENGTHS[request_path.stem]
        requests.append(request)
    assert Counter((request['method'], request['status']) for request in requests) == {
        ('GET', 200): 17, ('GET', 301): 2, ('HEAD', 200): 5}
    assert len(list(EVIDENCE.iterdir())) == 43
    print('24 request records: 19 body sizes/hashes and five successful header replies verified.')
    return requests


def validate_record(requests):
    """Check field completeness, address citations and reused evidence references."""
    text = (ROOT / 'record.md').read_text()
    fields = re.findall(r'^\| ([^|]+?) \| ([^\n]+) \|$', text, flags=re.MULTILINE)
    assert fields[0] == ('Field', 'Finding')
    assert tuple(label for label, _ in fields[1:25]) == FIELDS
    assert all(finding.strip() for _, finding in fields[1:25])
    urls = {request['address'] for request in requests}
    policy_rows = re.findall(r'^\| \[[^]]+\]\(([^)]+)\) \| <([^>]+)> \| ([^|]+) \| `([0-9a-f]{64})` \|$',
                             text, flags=re.MULTILINE)
    assert len(policy_rows) == 6
    for path, address, timestamp, digest in policy_rows:
        assert sha256(ROOT / path) == digest
        validate_time(timestamp.strip())
        urls.add(address)
    for filename in ('api.html', 'datasets.html', 'method.html'):
        request = json.loads((ROW_37 / f'{filename}.json').read_text())
        validate_time(request['utc'])
        assert sha256(ROW_37 / filename) == request['sha256']
        urls.add(request['address'])
    references = dict(re.findall(r'^\[([^]]+)\]: (https://\S+)$', text, flags=re.MULTILINE))
    assert set(references.values()) <= urls
    for label, finding in fields[1:25]:
        names = re.findall(r'\[[^]]+\]\[([^]]+)\]', finding)
        assert all(name in references for name in names)
        assert names or label in {'Row', 'Official pages', 'Terms files'}
    for relative_path in re.findall(r'\[[^]]+\]\(([^)#]+)(?:#[^)]+)?\)', text):
        assert (ROOT / relative_path).exists(), relative_path
    print('24 nonempty fields, citation URLs, six reused policy/robots hashes and three reused SAIPE page hashes verified.')


def validate_data():
    """Check the current CSV, release conflict, markers and selected boundaries."""
    with (EVIDENCE / 'cntysnap.csv').open(newline='') as handle:
        entries = list(csv.reader(handle, strict=True))
    assert len(entries) == 3218 and all(len(entry) == 33 for entry in entries)
    assert 'January 2026' in entries[1][0] and 'Release Date:  December 2022' in entries[2][0]
    assert entries[3] == ['State FIPS code', 'County FIPS code', 'Name'] + [f'Jul-{year}' for year in YEARS]
    data = entries[4:]
    by_id = {}
    for entry in data:
        identity = tuple(entry[:2])
        assert all(code.isdigit() for code in identity) and identity not in by_id
        by_id[identity] = entry
    assert len({entry[0] for entry in data}) == 51
    assert sum(entry[1] == '0' for entry in data) == 51
    assert all((entry[0], '0') in by_id for entry in data)
    assert ('11', '1') in by_id and by_id['1', '1'][3] == '7,616'
    assert not {'60', '66', '69', '72', '78'} & {entry[0] for entry in data}
    markers = Counter()
    for entry in data:
        for value in entry[3:]:
            if value in {'', ' -   ', '0'}:
                markers[value] += 1
            else:
                assert re.fullmatch(r'(?:[1-9]\d*|[1-9]\d{0,2}(?:,\d{3})+)', value), entry[:3]
    assert markers == {'': 662, ' -   ': 35, '0': 1}
    assert by_id['48', '269'][7] == '0' and by_id['15', '5'][3:] == [''] * 30
    counties = [entry for entry in data if entry[1] != '0']
    assert [sum(bool(entry[index]) for entry in counties) for index in range(3, 10)] == [3143, 3143, 3143, 3142, 3142, 3141, 3141]
    assert all(' -   ' not in entry[3:10] for entry in data)
    for entry in counties:
        if entry[0] == '9':
            assert bool(entry[5]) == (int(entry[1]) >= 100)
            assert bool(entry[6]) == (int(entry[1]) < 100)
    for code in ('63', '66'):
        assert by_id['2', code][7] and by_id['2', code][8] == ''
    assert by_id['2', '261'][7] == '' and by_id['2', '261'][8]
    print('CSV shape, 3,214 distinct IDs, 30 July columns, date conflict, native markers and two geographic transitions verified.')


def scan_credentials():
    """Scan paths and bytes of all worker artifacts without printing secret values."""
    matches = []
    for path in sorted(ROOT.rglob('*')):
        assert not path.is_symlink()
        if path.is_file():
            for label, pattern in SECRET_PATTERNS.items():
                count = len(re.findall(pattern, path.read_bytes()))
                count += len(re.findall(pattern, str(path.relative_to(ROOT)).encode()))
                if count:
                    matches.append((label, count))
    assert not matches, matches
    print('Zero Mapbox, GitHub, private-key and AWS access-key-ID pattern matches in worker artifacts.')


if __name__ == '__main__':
    request_records = validate_requests()
    validate_record(request_records)
    validate_data()
    scan_credentials()
