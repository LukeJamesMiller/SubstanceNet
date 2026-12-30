"""Validate archived CMS inventory evidence and print a CSV or sizing checks, offline."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROW_EVIDENCE = HERE.parent / 'research_20261203T022819Z-35c5d659_70da8b8920f1' / 'evidence'
CATALOG = HERE.parents[1] / 'row_16' / 'evidence' / 'legacy-catalog.txt'
CATALOG_HASH = '65f01ebf4e634d2b81b8f4f178d4d2716a6442a8eacec013efbad22bfdedad78'
TITLE = 'Medicare Part D Prescribers - by Provider'
ADVERTISED_BYTES = {
    2014: 579596506, 2016: 615073458, 2017: 631867428, 2018: 652962830,
    2019: 671751347, 2020: 675822659, 2021: 694392872, 2022: 737566989,
    2023: 761185821, 2024: 786130236,
}
CATALOG_YEARS = set(range(2013, 2025))
COLLECTION_DATA_YEARS = set(range(2017, 2026))
PREDECESSOR_YEAR = 2014
CSV_HEADER = (
    'data_year', 'scope_note', 'advertised_csv_bytes', 'csv_address', 'dated_api_address',
    'resources_address', 'catalog_title', 'catalog_modified', 'receipt_retrieved_utc',
    'receipt_body_sha256', 'receipt_path',
)
GIT_BLOB_LIMIT = 100 * 1024 ** 2
GIT_SPLIT_BYTES = 99 * 1024 ** 2
RELEASE_ASSET_LIMIT = 2 * 1024 ** 3
RELEASE_COUNT_LIMIT = 1000
SIX_PROJECTED_FIELDS = 6


def load_receipt(stem, sanitized=False):
    """Verify a retained body against its original or explicitly sanitized receipt."""
    receipt = json.loads((ROW_EVIDENCE / f'{stem}.json').read_bytes())
    size_and_hash = receipt["sanitization"] if sanitized else receipt
    body = (ROW_EVIDENCE / receipt["saved_body"]).read_bytes()
    assert receipt["status"] == 200 and receipt["method"] == "GET", stem
    assert len(body) == size_and_hash["bytes"], stem
    assert hashlib.sha256(body).hexdigest() == size_and_hash["sha256"], stem
    return receipt, body


def read_distributions():
    """Find the exact provider product and pair each annual CSV with its dated API."""
    body = CATALOG.read_bytes()
    assert hashlib.sha256(body).hexdigest() == CATALOG_HASH
    products = [item for item in json.loads(body)['dataset'] if item.get('title') == TITLE]
    assert len(products) == 1
    product = products[0]
    assert product['temporal'] == '2013-01-01/2024-12-31'
    assert product['accrualPeriodicity'] == 'R/P1Y'
    files = {}
    apis = {}
    aliases = []
    for distribution in product['distribution']:
        year = int(distribution['temporal'][:4])
        assert distribution['temporal'] == f'{year}-01-01/{year}-12-31'
        assert distribution['title'] == f'{TITLE} : {year}-12-03'
        assert distribution['modified'] == '2026-08-03'
        if distribution.get('description') == 'latest':
            assert distribution['format'] == 'API'
            aliases.append(distribution)
        elif distribution['format'] == 'CSV':
            assert year not in files
            files[year] = distribution
        else:
            assert distribution['format'] == 'API' and year not in apis
            apis[year] = distribution
    assert len(aliases) == 1 and aliases[0]['temporal'] == files[2024]['temporal']
    assert set(files) == set(apis) == CATALOG_YEARS
    return files, apis


def build_inventory():
    """Cross-check CSV links, resource URLs, and advertised bytes for each sized year."""
    files, apis = read_distributions()
    inventory = []
    sidecars = {}
    for year, catalog_file in sorted(files.items()):
        source_url = catalog_file['downloadURL']
        resources_url = catalog_file['resourcesAPI']
        assert apis[year]['resourcesAPI'] == resources_url
        receipt_info = ['', '', '']
        file_size = None
        if year in ADVERTISED_BYTES:
            stem = f'resources-{year}'
            receipt, body = load_receipt(stem)
            resources = json.loads(body)
            assert resources['meta']['success'] is True
            assert resources['links']['self']['href'] == receipt['url'] == resources_url
            rows = [item for item in resources['data'] if item['downloadURL'] == source_url]
            assert len(rows) == 1 and rows[0]['name'] == f'{TITLE} {year}'
            file_size = rows[0]['fileSize']
            assert type(file_size) is int and file_size == ADVERTISED_BYTES[year]
            assert len(resources['data']) == 6
            for item in resources['data']:
                address = item['downloadURL']
                if address != source_url:
                    assert sidecars.setdefault(address, item['fileSize']) == item['fileSize']
            receipt_info = [receipt['retrieved_utc'], receipt['sha256'],
                            (ROW_EVIDENCE / f'{stem}.json').relative_to(HERE.parents[2]).as_posix()]
        scope = 'in-period data year' if year in COLLECTION_DATA_YEARS else 'outside data period'
        if year == PREDECESSOR_YEAR:
            scope = 'current reissue of latest verified pre-2017 data year; not original vintage'
        inventory.append([year, scope, file_size, source_url, apis[year]['accessURL'], resources_url,
                          catalog_file['title'], catalog_file['modified'], *receipt_info])
    assert len({row[3] for row in inventory}) == len(inventory)
    return inventory, sidecars


def report_checks(inventory, sidecars):
    """Verify test and historical context, then calculate scoped totals and platform margins."""
    history, history_body = load_receipt('history-updated-prescriber-level-medicare-data', sanitized=True)
    assert b'Aug 18, 2016' in history_body and b'The new 2014 dataset' in history_body
    head = json.loads((ROW_EVIDENCE / 'csv-2024-headers.json').read_bytes())
    assert head['method'] == 'HEAD' and head['status'] == 200 and head['bytes'] == 0
    assert head['url'] == inventory[-1][3]
    assert 'content-length' not in {name.lower() for name in head['headers']}
    sample, sample_body = load_receipt('one-provider')
    sampled_rows = json.loads(sample_body)
    assert len(sampled_rows) == 1 and len(sampled_rows[0]) == SIX_PROJECTED_FIELDS
    assert sampled_rows[0]['Opioid_Tot_Clms'] == '0' and sampled_rows[0]['Opioid_Prscrbr_Rate'] == '0'
    in_period = {row[0]: row[2] for row in inventory if row[0] in COLLECTION_DATA_YEARS}
    assert set(in_period) == set(range(2017, 2025))
    assert len(ADVERTISED_BYTES) == sum(row[2] is not None for row in inventory)
    total_bytes = sum(in_period.values())
    reissue_bytes = total_bytes + ADVERTISED_BYTES[PREDECESSOR_YEAR]
    max_bytes = max(in_period.values())
    git_part_count = sum((size + GIT_SPLIT_BYTES - 1) // GIT_SPLIT_BYTES for size in in_period.values())
    predecessor_parts = (ADVERTISED_BYTES[PREDECESSOR_YEAR] + GIT_SPLIT_BYTES - 1) // GIT_SPLIT_BYTES
    assert all(GIT_BLOB_LIMIT < size < RELEASE_ASSET_LIMIT for size in ADVERTISED_BYTES.values())
    assert len(in_period) + 1 <= RELEASE_COUNT_LIMIT
    assert (total_bytes, reissue_bytes, max_bytes) == (5611680182, 6191276688, 786130236)
    print('PASS: catalog SHA-256; one exact provider product; 12 annual CSV/API pairs and one current API alias.')
    print('PASS: 10 original resource receipt sizes and SHA-256 hashes; 10 resource and catalog URL joins.')
    print(f'PASS: {len(sidecars)} unique associated documents/reports in those receipts, '
          f'{sum(sidecars.values()):,} advertised bytes, not included in the CSV subtotal.')
    print(f'PASS: sanitized August 18, 2016 announcement provenance: {history["url"]}')
    print('PASS: 2024 CSV HEAD receipt is HTTP 200 with no Content-Length; no CSV body.')
    print(f'PASS: dated API receipt and SHA-256; 1 row, {SIX_PROJECTED_FIELDS} fields, observed zero; '
          f'{sample["bytes"]} original bytes.')
    print(f'PASS: 8 in-period CSVs, {total_bytes:,} bytes; adding current 2014 reissue gives '
          f'9 CSVs, {reissue_bytes:,} bytes (sizing scenario only).')
    print(f'PASS: largest measured CSV listing 2024, {max_bytes:,} bytes; margin to the 2 GiB cap '
          f'{RELEASE_ASSET_LIMIT - max_bytes:,} bytes.')
    print(f'PASS: hypothetical 99 MiB git split needs {git_part_count} parts, '
          f'or {git_part_count + predecessor_parts} with the current 2014 reissue.')
    print('Not run: any network request, bulk data download, release upload, or coverage check on full CSVs.')


def main():
    """Run the requested offline view without writing or contacting a source."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('view', choices=('inventory', 'checks'))
    view = parser.parse_args().view
    inventory, sidecars = build_inventory()
    if view == 'inventory':
        writer = csv.writer(sys.stdout, lineterminator='\n')
        writer.writerow(CSV_HEADER)
        writer.writerows(inventory)
    else:
        report_checks(inventory, sidecars)


if __name__ == '__main__':
    main()
