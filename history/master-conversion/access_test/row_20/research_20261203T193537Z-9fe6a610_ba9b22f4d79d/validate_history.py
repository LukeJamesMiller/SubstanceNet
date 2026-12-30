"""Verify the TEDS history, reused rules, and prior report denial offline."""

import datetime
import hashlib
import json
import re

from history_probe import BYTE_LIMIT, HOST, RESOURCE_TEMPLATE, ROOT, SECRET_PATTERN, USER_AGENT, VIEW_IDS

PRIOR_ROOT = ROOT.parent / 'research_20261203T022819Z-35c5d659_0d8801ba93bb'
ROBOTS_ROOT = ROOT.parents[1] / 'row_12'
ROW19_HISTORY = ROOT.parents[1] / 'row_19' / 'research_20261203T193537Z-9fe6a610_3f91a7f6ae89'
RECEIPTS_NAME = 'requests.jsonl'
VIEW_ID = VIEW_IDS['report-history']
SOURCE_ID = 'jqdg-y95v'
REPORT = 'https://www.samhsa.gov/data/report/2022-teds-annual-report'
ARCHIVE = f'{HOST}/d/{VIEW_ID}'
PROFILE = f'{HOST}/api/views/{VIEW_ID}.json'
REQUEST = HOST + RESOURCE_TEMPLATE.format(view_id=VIEW_ID)
URL_PATTERN = re.compile(r'https?://[^\s"<>\\]+')
HARVEST_KEYS = {'Harvest Source Title', 'Harvest Source URI', 'Last Harvest Performed'}
ENCODED_FIELDS = ('metadata_published', 'metadata_updates', 'column_level_metadata',
                  'column_level_metadata_updates')
EXPECTED_FIELDS = {'update_date', 'days_since_update', 'user', 'archive_link', *ENCODED_FIELDS}
EXPECTED_DATES = ('2025-07-30', '2025-09-05')
AUDITED_FILES = ('evidence/report-history.body', 'requests.jsonl', 'history_probe.py',
                 'validate_history.py', 'supplement.md')


def read_receipts(directory):
    """Read JSON Lines request provenance."""
    return [json.loads(line) for line in (directory / RECEIPTS_NAME).read_text().splitlines()]


def check_bytes(body, size, expected_hash):
    """Match an archive, profile or rules body against its original receipt."""
    assert len(body) == size <= BYTE_LIMIT
    assert hashlib.sha256(body).hexdigest() == expected_hash


def check_reused_evidence(receipt):
    """Confirm the profile row count, prior HTTP 403 and retained host rules."""
    earlier = {entry['url']: entry for entry in read_receipts(PRIOR_ROOT)}
    assert earlier[REPORT]['status'] == 403
    profile_receipt = earlier[PROFILE]
    assert profile_receipt['status'] == 200
    profile_body = (PRIOR_ROOT / profile_receipt['path']).read_bytes()
    check_bytes(profile_body, profile_receipt['size'], profile_receipt['sha256'])
    profile = json.loads(profile_body)
    assert profile['id'] == VIEW_ID and SOURCE_ID in profile['name']
    count = next(column['cachedContents']['count'] for column in profile['columns']
                 if column['fieldName'] == 'update_date')
    robots = (ROBOTS_ROOT / 'evidence' / 'hhs-robots.txt').read_bytes()
    robots_receipt = json.loads((ROBOTS_ROOT / 'requests' / 'hhs-robots.json').read_bytes())
    assert robots_receipt['address'] == HOST + '/robots.txt' and robots_receipt['status'] == 200
    check_bytes(robots, robots_receipt['bytes'], robots_receipt['sha256'])
    assert b'Crawl-delay: 1' in robots and b'Disallow: /resource' not in robots
    prior_hhs = max(datetime.datetime.fromisoformat(entry['utc'])
                    for entry in read_receipts(ROW19_HISTORY))
    current = datetime.datetime.fromisoformat(receipt['utc'])
    assert current.utcoffset() == datetime.timedelta(0)
    assert current - prior_hhs >= datetime.timedelta(seconds=1)
    return int(count)


def check_history(rows):
    """Decode the history fields and compare metadata, destinations, and changes."""
    rows.sort(key=lambda row: row['update_date'])
    published_snapshots = []
    for row, expected_date in zip(rows, EXPECTED_DATES, strict=True):
        assert set(row) == EXPECTED_FIELDS
        assert row['update_date'].startswith(expected_date)
        for field in ENCODED_FIELDS:
            row[field] = json.loads(row[field])
        assert row['archive_link'] == {'url': REPORT}
        assert row['column_level_metadata'] == row['column_level_metadata_updates'] == []
        published = row['metadata_published']
        assert published['Access Rights'] == 'Public - No restrictions on access'
        assert published['View Data Source'] == REPORT
        assert set(URL_PATTERN.findall(json.dumps(row))) == {REPORT, ARCHIVE}
        updates = row['metadata_updates']
        assert updates['updates'] == updates['deletions'] == {}
        additions = updates['additions']
        if expected_date == EXPECTED_DATES[0]:
            assert additions == {}
        else:
            assert set(additions) == HARVEST_KEYS and additions['Harvest Source URI'] == REPORT
        assert all(published.get(key) == value for key, value in additions.items())
        published_snapshots.append({key: value for key, value in published.items() if key not in additions})
    assert published_snapshots[0] == published_snapshots[1]
    return sorted(published_snapshots[0])


def main():
    """Run all checks without repeating either the HHS or failed SAMHSA requests."""
    receipt, = read_receipts(ROOT)
    assert receipt['address'] == REQUEST and receipt['method'] == 'GET'
    assert receipt['status'] == 200 and receipt['content_type'].startswith('application/json')
    assert receipt['user_agent'] == USER_AGENT
    body = (ROOT / receipt['evidence']).read_bytes()
    check_bytes(body, receipt['bytes'], receipt['sha256'])
    rows = json.loads(body)
    assert len(rows) == check_reused_evidence(receipt) == len(EXPECTED_DATES) == 2
    fields = check_history(rows)
    for name in AUDITED_FILES:
        assert not SECRET_PATTERN.search((ROOT / name).read_bytes()), name
    print(f'PASS: one HTTP 200 receipt; {len(body)} bytes and SHA-256 verified; two metadata rows')
    print('PASS: retained profile and robots hashes, prior report HTTP 403, and known HHS request spacing')
    print('PASS: all five importable artifacts screened; no credential pattern detected')
    print('Published fields (excluding harvest additions): ' + ', '.join(fields))


if __name__ == '__main__':
    main()
