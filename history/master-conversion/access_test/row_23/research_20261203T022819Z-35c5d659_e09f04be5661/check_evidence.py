"""Validate preserved CBP source evidence without network requests."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from urllib import robotparser

ROOT = Path(__file__).parent
RECORD = ROOT / 'record.md'
REQUESTS = ROOT / 'requests.json'
LIMIT = 10_000_000
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
FIELDS = ['FY', 'Month (abbv)', 'Component', 'Region', 'Land Filter', 'Area of Responsibility', 'Drug Type', 'Count of Event', 'Sum Qty (lbs)']
MONTHS = set('OCT NOV DEC JAN FEB MAR APR MAY JUN JUL AUG SEP'.split())
AREAS = {'Office of Field Operations': ('FIELD OFFICE', 21), 'U.S. Border Patrol': ('SECTOR', 20)}
FISCAL_ROWS = {'2023': 2365, '2024': 2481, '2025': 2491}
ROBOT_PATH = '/sites/default/files/assets/documents/'
FIELD_COUNT = 24
PATTERNS = (
    re.compile(rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+', re.I),
    re.compile(rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{24,}|github_pat_[A-Za-z0-9_]{24,}|AIza[A-Za-z0-9_-]{35})\b'),
    re.compile(rb'-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----'),
    re.compile(rb'(?:client_secret|access_token|api[_-]?key)["\']?\s*[:=]\s*["\'][A-Za-z0-9_.-]{28,}["\']', re.I),
)


def check_requests():
    """Verify the request inventory, authorization sequence and evidence integrity."""
    entries = json.loads(REQUESTS.read_text())
    named = {entry['name']: entry for entry in entries}
    assert len(entries) == len(named) == 19
    for entry in entries:
        assert entry['url'].startswith('https://')
        assert datetime.fromisoformat(entry['time_utc']).tzinfo is not None
        body = (ROOT / entry['body']).read_bytes()
        assert len(body) == entry['bytes'] <= LIMIT
        assert hashlib.sha256(body).hexdigest() == entry['sha256']
        assert ROBOT_PATH not in entry['url']
    assert {path.name for path in ROOT.glob('*.response')} == {entry['body'] for entry in entries}
    data = [entry for entry in entries if entry['role'] == 'data']
    assert len(data) == 1 and data[0]['name'] == 'fy22-fy25'
    sample = data[0]
    for name in ('cbp-policy', 'copyright', 'cbp-robots'):
        assert named[name]['status'] == 200
        assert datetime.fromisoformat(named[name]['time_utc']) < datetime.fromisoformat(sample['time_utc'])
    assert sample['status'] == 200 and sample['headers']['content-type'] == 'text/csv'
    assert sample['bytes'] == 778350
    robots = robotparser.RobotFileParser(named['cbp-robots']['url'])
    directives = (ROOT / named['cbp-robots']['body']).read_text().splitlines()
    robots.parse([line for line in directives if line.strip() and not line.lstrip().startswith('#')])
    assert robots.can_fetch(USER_AGENT, sample['url'])
    assert not robots.can_fetch(USER_AGENT, 'https://www.cbp.gov' + ROBOT_PATH + '2022-Oct/nationwide-drugs-fy19-fy22.csv')
    print('19 response files match logged URLs, timestamps, sizes and hashes; one data GET followed CBP policy and robots review.')
    return ROOT / sample['body']


def check_csv(path):
    """Validate dimensions and published numeric fields without rewriting evidence."""
    year_totals = Counter()
    months_by_year = defaultdict(set)
    areas_by_component = defaultdict(set)
    dimension_keys = set()
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source)
        assert reader.fieldnames == FIELDS
        for row in reader:
            assert set(row) == set(FIELDS)
            assert all(isinstance(value, str) and value for value in row.values())
            year = row['FY']
            year_totals[year] += 1
            months_by_year[year].add(row['Month (abbv)'])
            component = row['Component']
            area = row['Area of Responsibility']
            assert area.endswith(AREAS[component][0])
            areas_by_component[component].add(area)
            assert int(row['Count of Event']) >= 0
            assert Decimal(row['Sum Qty (lbs)']).is_finite()
            dimensions = tuple(row[field] for field in FIELDS[:-2])
            assert dimensions not in dimension_keys
            dimension_keys.add(dimensions)
    assert year_totals == FISCAL_ROWS
    assert all(months == MONTHS for months in months_by_year.values())
    assert set(areas_by_component) == set(AREAS)
    for component, (_, expected_count) in AREAS.items():
        assert len(areas_by_component[component]) == expected_count
    print('Nine columns, 7,337 unique dimension keys, no blank cells, numeric measures, 36 fiscal year-month labels, and 41 component-area names verified.')


def check_record():
    """Check the row record schema and scan every owned artifact for sensitive patterns."""
    table_rows = []
    for line in RECORD.read_text().split('\n## Release inventory')[0].splitlines():
        if not line.startswith('| ') or line.startswith('| Field |'):
            continue
        cells = line.split('|')
        assert len(cells) == 4 and cells[1].strip() and cells[2].strip(), line
        table_rows.append(cells[1].strip())
    assert len(table_rows) == len(set(table_rows)) == FIELD_COUNT
    for path in ROOT.iterdir():
        assert path.is_file() and not path.is_symlink()
        contents = path.read_bytes()
        count = sum(len(pattern.findall(contents)) for pattern in PATTERNS)
        assert not count, f'{path.name}: {count} credential-pattern matches'
    print('24 unique record fields are filled; every owned file passed the credential-pattern scan (zero matches).')


def main():
    """Run all local checks and fail on the first mismatch."""
    sample_path = check_requests()
    check_csv(sample_path)
    check_record()


if __name__ == '__main__':
    main()
