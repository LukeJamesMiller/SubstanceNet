"""Check the row 30 history response against retained profiles and receipts offline."""

import argparse
import datetime
import hashlib
import json
import re
from pathlib import Path
from urllib.robotparser import RobotFileParser

from history_probe import BYTE_LIMIT, HOST, RECEIPTS, RESOURCE_TEMPLATE, ROOT, SECRET_PATTERN, USER_AGENT

PRIOR_ROOT = ROOT.parent / 'research_20261203T022819Z-35c5d659_9645a24ca7ae'
ACCESS_ROOT = ROOT.parents[1]
ROBOTS_ROOT = ACCESS_ROOT / 'row_12'
POLICY_ROOT = ACCESS_ROOT / 'row_19' / 'research_20261203T022819Z-35c5d659_d396bbe929ef'
VIEW_ID = 'a5cf-hdbr'
ORIGINAL_ID = '4p2u-z9ym'
REPORT_URL = 'https://www.samhsa.gov/data/report/2024-national-directory-drug-and-alcohol-use-treatment'
HHS_POLICY_URL = 'https://www.hhs.gov/web/policies-and-standards/hhs-web-policies/index.html'
SAMHSA_POLICY_URL = 'https://www.samhsa.gov/about/laws-regulations-policies/website'
ARCHIVE_URL = HOST + '/d/' + VIEW_ID
HISTORY_URL = HOST + RESOURCE_TEMPLATE.format(view_id=VIEW_ID)
URL_PATTERN = re.compile(r'https?://[^\s"<>\\]+')
METADATA_COLUMNS = ('metadata_published', 'metadata_updates', 'column_level_metadata', 'column_level_metadata_updates')
ROW_KEYS = {'update_date', 'days_since_update', 'user', 'archive_link', *METADATA_COLUMNS}
DATES = ('2025-07-30T14:39:01.000', '2025-09-05T20:15:55.000')
HARVEST_ADDITIONS = {'Harvest Source Title': 'samhsa.gov', 'Harvest Source URI': REPORT_URL,
                     'Last Harvest Performed': '2025-07-14 08:37:24'}


def read_receipts(path):
    """Read a bounded run's local, newline-delimited request receipts."""
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def verify_bytes(path, size, digest):
    """Verify retained evidence without rerequesting it."""
    body = path.read_bytes()
    assert len(body) == size <= BYTE_LIMIT, path
    assert hashlib.sha256(body).hexdigest() == digest, path
    return body


def verify_previous_response(prior_root, address, status):
    """Verify the matching retained profile, report denial, or policy receipt."""
    receipt, = [item for item in read_receipts(prior_root / 'requests.jsonl') if item['url'] == address]
    assert receipt['status'] == status
    assert datetime.datetime.fromisoformat(receipt['utc']).utcoffset() == datetime.timedelta(0)
    return verify_bytes(prior_root / receipt['path'], receipt['size'], receipt['sha256'])


def check_robots():
    """Verify the reused HHS portal rules and confirm the history path is permitted."""
    receipt = json.loads((ROBOTS_ROOT / 'requests' / 'hhs-robots.json').read_bytes())
    assert receipt['address'] == HOST + '/robots.txt' and receipt['status'] == 200
    body = verify_bytes(ROBOTS_ROOT / 'evidence' / 'hhs-robots.txt', receipt['bytes'], receipt['sha256'])
    robots = RobotFileParser()
    robots.parse(body.decode().splitlines())
    assert robots.crawl_delay(USER_AGENT) == 1 and robots.can_fetch(USER_AGENT, HISTORY_URL)


def check_history():
    """Compare actual rows with the profiles and inventory all links and edits."""
    receipt, = read_receipts(RECEIPTS)
    assert receipt['address'] == HISTORY_URL and receipt['user_agent'] == USER_AGENT
    assert receipt['method'] == 'GET' and receipt['status'] == 200
    assert receipt['content_type'].startswith('application/json')
    request_time = datetime.datetime.fromisoformat(receipt['utc'])
    assert request_time.utcoffset() == datetime.timedelta(0)
    body = verify_bytes(ROOT / receipt['evidence'], receipt['bytes'], receipt['sha256'])
    assert not SECRET_PATTERN.search(body)
    rows = json.loads(body)
    profile = json.loads(verify_previous_response(PRIOR_ROOT, HOST + f'/api/views/{VIEW_ID}.json', 200))
    link_profile = json.loads(verify_previous_response(PRIOR_ROOT, HOST + f'/api/views/{ORIGINAL_ID}.json', 200))
    assert profile['id'] == VIEW_ID and profile['viewType'] == 'tabular'
    assert link_profile['id'] == ORIGINAL_ID and link_profile['viewType'] == 'href'
    assert link_profile['columns'] == []
    assert link_profile['metadata']['accessPoints']['View Data Source'] == REPORT_URL
    assert link_profile['metadata']['custom_fields']['Archive']['Archive Repository'] == ARCHIVE_URL
    date_profile, = [column for column in profile['columns'] if column['fieldName'] == 'update_date']
    assert len(rows) == int(date_profile['cachedContents']['count']) == len(DATES) == 2
    for row, date in zip(sorted(rows, key=lambda row: row['update_date']), DATES, strict=True):
        assert set(row) == ROW_KEYS and row['update_date'] == date
        assert row['archive_link']['url'] == REPORT_URL
        for field in METADATA_COLUMNS:
            row[field] = json.loads(row[field])
        assert row['column_level_metadata'] == row['column_level_metadata_updates'] == []
        changes = row['metadata_updates']
        assert changes['updates'] == changes['deletions'] == {}
        expected_additions = {} if date == DATES[0] else HARVEST_ADDITIONS
        assert changes['additions'] == expected_additions
        published = row['metadata_published']
        assert published['description'] == link_profile['description']
        assert published['Access Rights'] == 'Public - No restrictions on access'
        assert not any('license' in key.casefold() or 'distribution' in key.casefold() for key in published)
        assert set(URL_PATTERN.findall(json.dumps(row))) == {REPORT_URL, ARCHIVE_URL}
    print(f'One HTTP 200 receipt; two catalog metadata history rows; {len(body)} bytes; no alternate links.')
    return request_time


def main():
    """Validate evidence, prior denials, robots, and optional concurrent spacing."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--row-20-receipts', type=Path, help='Optional path to the concurrent row 20 request log.')
    arguments = parser.parse_args()
    request_time = check_history()
    check_robots()
    verify_previous_response(PRIOR_ROOT, REPORT_URL, 403)
    verify_previous_response(PRIOR_ROOT, SAMHSA_POLICY_URL, 403)
    verify_previous_response(POLICY_ROOT, HHS_POLICY_URL, 403)
    if arguments.row_20_receipts:
        earlier_receipt, = read_receipts(arguments.row_20_receipts)
        assert earlier_receipt['address'].startswith(HOST + '/resource/')
        interval = request_time - datetime.datetime.fromisoformat(earlier_receipt['utc'])
        assert interval.total_seconds() >= 20
        print(f'Concurrent HHS request spacing: {interval.total_seconds():.6f} seconds.')
    print('Passed response and robots hashes, scope, prior denials, archive shape, edits, URL inventory, and credential screen.')


if __name__ == '__main__':
    main()
