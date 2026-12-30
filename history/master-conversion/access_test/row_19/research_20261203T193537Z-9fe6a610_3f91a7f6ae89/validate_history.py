"""Verify the preserved archive evidence and compare its links with prior requests."""

import datetime
import hashlib
import json
import re

from history_probe import BYTE_LIMIT, HOST, RESOURCE_TEMPLATE, ROOT, SECRET_PATTERN, VIEW_IDS

PRIOR_ROOT = ROOT.parent / 'research_20261203T022819Z-35c5d659_d396bbe929ef'
PRIOR_RECEIPTS = PRIOR_ROOT / 'requests.jsonl'
HISTORY_RECEIPTS = ROOT / 'requests.jsonl'
FIRST_PARTY_URL = re.compile(r'https?://[^\s"<>\\]+')
PRODUCTS = {
    'tables': ('estimates-tables', 'rm7a-84gv', 'archive-tables.json'),
    'definitions': ('definitions', 'pvqa-v9a4', 'archive-definitions.json'),
    'shapes': ('shapefile', 'tzbx-w9xp', 'archive-shapes.json'),
}
SAMHSA_PREFIX = 'https://www.samhsa.gov/data/report/2016-2018-nsduh-substate-region-'
DATE_PREFIXES = ('2025-07-30', '2025-09-05')
HARVEST_KEYS = {'Harvest Source Title', 'Harvest Source URI', 'Last Harvest Performed'}
ARCHIVE_METADATA_COLUMNS = ('metadata_published', 'metadata_updates', 'column_level_metadata',
                            'column_level_metadata_updates')
ROW_FIELDS = {'update_date', 'days_since_update', 'user', 'archive_link', *ARCHIVE_METADATA_COLUMNS}


def read_receipts(path):
    """Read one JSON receipt per line."""
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def collect_urls(value):
    """Find URLs recursively, including the nested JSON decoded by the caller."""
    if isinstance(value, str):
        return set(FIRST_PARTY_URL.findall(value))
    if isinstance(value, (list, dict)):
        children = value if isinstance(value, list) else [*value.keys(), *value.values()]
        found = set()
        for child in children:
            found.update(collect_urls(child))
        return found
    return set()


def check_archive(label, receipt, previous_failures):
    """Verify one body's receipt, row count, historical edits and complete URL set."""
    view_id = VIEW_IDS[label]
    suffix, original_id, profile_name = PRODUCTS[label]
    original_url = SAMHSA_PREFIX + suffix
    assert original_url in previous_failures, original_url
    assert receipt['address'] == HOST + RESOURCE_TEMPLATE.format(view_id=view_id)
    assert receipt['status'] == 200 and receipt['content_type'].startswith('application/json')
    assert datetime.datetime.fromisoformat(receipt['utc']).utcoffset() == datetime.timedelta(0)
    body = (ROOT / receipt['evidence']).read_bytes()
    assert len(body) == receipt['bytes'] <= BYTE_LIMIT
    assert hashlib.sha256(body).hexdigest() == receipt['sha256']
    assert not SECRET_PATTERN.search(body)
    rows = json.loads(body)
    profile = json.loads((PRIOR_ROOT / 'evidence' / profile_name).read_bytes())
    profile_count = next(column['cachedContents']['count'] for column in profile['columns']
                         if column['fieldName'] == 'update_date')
    assert profile['id'] == view_id and original_id in profile['name']
    assert len(rows) == int(profile_count) == len(DATE_PREFIXES) == 2
    rows.sort(key=lambda row: row['update_date'])
    for row, date_prefix in zip(rows, DATE_PREFIXES, strict=True):
        assert set(row) == ROW_FIELDS
        assert row['update_date'].startswith(date_prefix)
        for field in ARCHIVE_METADATA_COLUMNS:
            row[field] = json.loads(row[field])
        changes = row['metadata_updates']
        assert changes['updates'] == changes['deletions'] == {}
        additions = changes['additions']
        if date_prefix == DATE_PREFIXES[0]:
            assert additions == {}
        else:
            assert set(additions) == HARVEST_KEYS
            assert additions['Harvest Source URI'] == original_url
        assert row['column_level_metadata'] == row['column_level_metadata_updates'] == []
        assert row['archive_link']['url'] == original_url
        published = row['metadata_published']
        assert published['Access Rights'] == 'Public - No restrictions on access'
        assert 'license' not in published and 'distribution' not in published
        assert collect_urls(row) == {original_url, HOST + '/d/' + view_id}
    print(f'{label}: 2 metadata rows, no replacement links, hash and size verified ({len(body)} bytes)')


def main():
    """Verify all three requested archive resources and the reused robots receipt."""
    receipts = read_receipts(HISTORY_RECEIPTS)
    assert len(receipts) == len(VIEW_IDS) == 3
    robots_root = ROOT.parents[1] / 'row_12'
    robots_bytes = (robots_root / 'evidence' / 'hhs-robots.txt').read_bytes()
    robots_receipt = json.loads((robots_root / 'requests' / 'hhs-robots.json').read_bytes())
    assert robots_receipt['address'] == HOST + '/robots.txt' and robots_receipt['status'] == 200
    assert len(robots_bytes) == robots_receipt['bytes']
    assert hashlib.sha256(robots_bytes).hexdigest() == robots_receipt['sha256']
    assert b'Crawl-delay: 1' in robots_bytes
    previous_failures = set()
    for receipt in read_receipts(PRIOR_RECEIPTS):
        if receipt.get('status') == 403:
            previous_failures.add(receipt["url"])
    for label, receipt in zip(VIEW_IDS, receipts, strict=True):
        check_archive(label, receipt, previous_failures)
    for earlier, later in zip(receipts, receipts[1:]):
        interval = datetime.datetime.fromisoformat(later['utc']) - datetime.datetime.fromisoformat(earlier['utc'])
        assert interval.total_seconds() >= 1
    print('3 HTTP 200 receipts and 6 metadata history rows verified; no new first-party links')


if __name__ == '__main__':
    main()
