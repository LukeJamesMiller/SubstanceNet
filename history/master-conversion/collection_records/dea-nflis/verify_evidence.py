"""Verify saved row 21 catalog and public evidence without network access."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from probe import guard
from recent_catalog import PAGE_COUNT, parse_rows

ROOT = Path(__file__).resolve().parent
LEDGER = ROOT / 'requests.json'
RECENT_INVENTORY = ROOT / 'recent-catalog.json'
EXPECTED_ARCHIVE_YEARS = list(range(2007, 2023))
PUBLIC_ZIP_YEAR = re.compile(rb'(\d{4}) Public Data</td>')


def verify():
    """Check published copies and derive exact catalog coverage from held responses."""
    receipts = {record['label']: record for record in json.loads(LEDGER.read_text())}
    assert len(receipts) == 16, f'Expected 16 recorded requests, found {len(receipts)}'
    assert all('error' not in record for record in receipts.values())
    assert receipts['current-robots']['status'] == 404
    assert all(record['status'] == 200 for label, record in receipts.items() if label != 'current-robots')
    bodies = {}
    for label, receipt in receipts.items():
        if 'file' not in receipt:
            assert receipt['method'] == 'HEAD'
            continue
        path = (ROOT / receipt['file']).resolve()
        assert path.parent == ROOT / 'evidence'
        contents = path.read_bytes()
        assert len(contents) == receipt['bytes']
        assert hashlib.sha256(contents).hexdigest() == receipt['sha256']
        assert not guard(contents), f'Credential-pattern hit in {path.name}'
        if 'redactions' in receipt:
            assert path.name.endswith('.sanitized.body') and receipt['original_sha256'] != receipt['sha256']
        bodies[label] = contents
    assert len(bodies) == 12
    package_years = []
    for label in ('inventory-paging-filter', 'inventory-page-two'):
        package_years.extend(int(year) for year in PUBLIC_ZIP_YEAR.findall(bodies[label]))
    assert sorted(package_years) == EXPECTED_ARCHIVE_YEARS
    recent = parse_rows(bodies['recent-filter']) + parse_rows(bodies['recent-offset-15'])
    paginator = PAGE_COUNT.search(bodies['recent-filter'])
    assert paginator and int(paginator.group(3)) == len(recent)
    assert recent == json.loads(RECENT_INVENTORY.read_text())
    recent_zip_titles = [record['title'] for record in recent if record['category'] == 'Public Data Sets']
    assert recent_zip_titles == ['2022 Public Data']
    print(f'{len(receipts)} responses; {len(bodies)} byte/hash and credential-pattern checks passed; '
          f'{len(package_years)} public ZIP listings ({min(package_years)}–{max(package_years)}); '
          f'{len(recent)} recent NFLIS-Drug listings: {dict(Counter(record["category"] for record in recent))}')


if __name__ == '__main__':
    verify()
