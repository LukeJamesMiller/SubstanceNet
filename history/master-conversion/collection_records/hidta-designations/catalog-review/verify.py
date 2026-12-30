"""Verify preserved discovery evidence and the already collected 2017 notice."""
import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from probe import CREDENTIAL, EVIDENCE

REPOSITORY = Path(__file__).resolve().parents[3]
SNAPSHOT = REPOSITORY / 'snapshots/first-2025-12/row_08'
ORIGINAL = SNAPSHOT / '2017-20937.htm'
EXPECTED_NOTICE_SHA256 = '9189a3fd4bf31dae0f98d74c077e32064a94bb3db55702eb13b873323dc65d53'
EXPECTED_ITEMS = {'usps-hidta-shape-item.json': 33626364, 'usps-hidta-geojson-item.json': 143498086}


def read_json(path):
    """Read retained JSON without modifying it."""
    return json.loads(path.read_bytes())


def verify_evidence():
    """Verify body integrity and scan retained files for secret-token patterns."""
    ledger = sorted(EVIDENCE.glob('*.receipt.json'))
    assert len(ledger) == 26
    body_bytes = 0
    for ledger_file in ledger:
        receipt = read_json(ledger_file)
        assert datetime.fromisoformat(receipt['retrieved_utc']).utcoffset() is not None
        path = ledger_file.with_name(ledger_file.name.removesuffix('.receipt.json'))
        body = path.read_bytes()
        assert len(body) == receipt['bytes'], path
        assert hashlib.sha256(body).hexdigest() == receipt['sha256'], path
        assert not CREDENTIAL.search(body), path
        assert not CREDENTIAL.search(ledger_file.read_bytes()), ledger_file
        assert 'archive.org' not in receipt['url'], ledger_file
        body_bytes += len(body)
    print(f'{len(ledger)} HTTP receipts and bodies verified, {body_bytes:,} bytes; zero secret-pattern matches; no Archive.org requests.')


def verify_catalogs():
    """Check catalog counts, dates, lack of observation metadata, and the OJP result."""
    cutoff = datetime(2018, 1, 1, tzinfo=timezone.utc).timestamp() * 1000
    for name, expected_count in (('arcgis-hidta.json', 45), ('arcgis-hidta-date.json', 10)):
        document = read_json(EVIDENCE / name)
        assert document['total'] == len(document['results']) == expected_count and document['nextStart'] == -1
        if name == 'arcgis-hidta-date.json':
            assert all(item['created'] < cutoff for item in document['results'])
        print(f'{name}: {expected_count} items; no remaining pages.')
    for name, expected_size in EXPECTED_ITEMS.items():
        item = read_json(EVIDENCE / name)
        assert datetime.fromtimestamp(item['created'] / 1000, timezone.utc).date().isoformat() == '2024-05-10'
        assert item['size'] == expected_size
        assert all(item[key] is None for key in ('description', 'snippet', 'licenseInfo', 'accessInformation', 'documentation'))
        print(f'{name}: catalog creation date 2024-05-10; no observation date, roster description or item license in metadata.')
    for path in sorted(EVIDENCE.glob('datagov-*catalog.html')):
        text = path.read_text()
        assert 'Found <strong>0</strong> datasets.' in text
        assert not re.search(r'href="/dataset/[^"#?]+', text)
        print(f'{path.name}: 0 catalog datasets.')
    targeted = (EVIDENCE / 'ojp-ndta2017-search.html').read_text()
    broad = (EVIDENCE / 'ojp-drug-threat-search.html').read_text()
    assert not re.search(r'href="/ncjrs/virtual-library/abstracts/[^\"]+', targeted)
    broad_links = set(re.findall(r'href="(/ncjrs/virtual-library/abstracts/[^\"]+)', broad))
    assert broad_links and not any('2017' in link for link in broad_links)
    print(f'OJP: 0 abstract links for exact 2017 search; {len(broad_links)} unique abstract links on first broad page, none for 2017.')


def verify_notice():
    """Check native 2017 published change records without converting them into membership."""
    assert hashlib.sha256(ORIGINAL.read_bytes()).hexdigest() == EXPECTED_NOTICE_SHA256
    assert 'effective \nJuly 10, 2017.' in ORIGINAL.read_text()
    with (SNAPSHOT / 'designation-events.csv').open(newline='') as file:
        rows = [row for row in csv.reader(file) if any('2017-20937' in field for field in row)]
    assert len(rows) == 18 and all(row[0] == 'county' and row[-1] == EXPECTED_NOTICE_SHA256 for row in rows)
    additions = [row for row in rows if row[5] == 'designation']
    assert len(additions) == 16 and all(row[3:5] == ['', ''] for row in additions)
    removals = {(row[10], row[11], row[3]) for row in rows if row[5] == 'removal'}
    assert removals == {('Orange', 'Texas', '2017-07-10'), ('San Patricio', 'Texas', '2017-07-10')}
    print('Existing notice hash and 18 linked change rows verified: 16 additions and two explicitly dated removals; not a national roster.')


if __name__ == '__main__':
    verify_evidence()
    verify_catalogs()
    verify_notice()
