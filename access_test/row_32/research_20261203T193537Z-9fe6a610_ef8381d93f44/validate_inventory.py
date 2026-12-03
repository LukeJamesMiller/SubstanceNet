"""Reconstruct the CDC PLACES county inventory from retained public metadata."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

DIRECTORY = Path(__file__).resolve().parent
EVIDENCE = DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_61f630071b82' / 'evidence'
DOMAIN = 'https://data.cdc.gov'
BODY_LIMIT = 10_000_000
EDITIONS = {2020: 'dv4u-3x3q', 2021: 'pqpp-u99h', 2022: 'duw2-7jbt',
            2023: 'h3ej-a9ec', 2024: 'fu4u-a9bh', 2025: 'swc5-untb'}
COUNTY_TITLE = re.compile(r'^PLACES: Local Data for Better Health, County Data,? (\d{4}) release$')
MEASURES = re.compile(r'includes estimates for (\d+) measures:')
COMPRESSED_URL = re.compile(r'https?[^"\s<>]+?\.(?:zip|gz|gzip|tgz|bz2|7z)(?=[?#"\s<>]|$)', re.I)
SIZE_KEY = re.compile(r'"[^"\s]*(?:size|bytes|attachment|compress)[^"\s]*"\s*:', re.I)
TABLE_HEADER = (
    '| CDC edition / profile | Portal publication date | Portal rows updated | '
    'BRFSS year: rows | Total rows | Measures described | Columns |',
    '|---|---|---|---|---:|---:|---:|',
)


def read_receipt(label):
    """Read the retained receipt without making a network request."""
    return json.loads((EVIDENCE / f'{label}.request.json').read_bytes())


def read_body(label):
    """Verify original byte provenance and parse a retained JSON response."""
    receipt = read_receipt(label)
    assert receipt['method'] == 'GET' and receipt['status'] == 200
    assert receipt['url'].startswith(DOMAIN + '/')
    assert datetime.fromisoformat(receipt['retrieved_at_utc']).utcoffset().total_seconds() == 0
    assert receipt['body'] == f'{label}.body'
    response = (EVIDENCE / receipt['body']).read_bytes()
    assert len(response) == receipt['bytes'] <= BODY_LIMIT
    assert sha256(response).hexdigest() == receipt['sha256']
    return json.loads(response), response.decode('utf-8')


def county_results(label):
    """Extract all matching PLACES county titles in a retained catalog search page."""
    catalog, _response = read_body(label)
    results = {}
    for entry in catalog['results']:
        resource = entry['resource']
        match = COUNTY_TITLE.fullmatch(resource['name'])
        if match:
            edition = int(match.group(1))
            assert edition not in results
            assert resource['type'] == 'dataset' and resource['blob_mime_type'] is None
            assert not SIZE_KEY.search(json.dumps(entry))
            assert not COMPRESSED_URL.search(json.dumps(entry))
            results[edition] = resource
    assert {edition: resource['id'] for edition, resource in results.items()} == EDITIONS
    return results


def edition_row(edition, identifier, resource):
    """Reconcile a county profile, catalog dates, row counts and CSV receipt."""
    label = f'profile-{edition}'
    profile, response = read_body(label)
    url = f'{DOMAIN}/api/views/{identifier}.json'
    assert read_receipt(label)['url'] == url
    assert profile['id'] == identifier == resource['id']
    assert profile['name'] == resource['name']
    assert profile['license']['name'] == 'Public Domain'
    assert profile['publicationStage'] == 'published'
    assert not SIZE_KEY.search(response) and not COMPRESSED_URL.search(response)
    for profile_key, catalog_key in (('publicationDate', 'publication_date'),
                                     ('rowsUpdatedAt', 'data_updated_at'),
                                     ('createdAt', 'createdAt')):
        catalog_time = datetime.fromisoformat(resource[catalog_key].replace('Z', '+00:00'))
        assert datetime.fromtimestamp(profile[profile_key], timezone.utc) == catalog_time
    published = datetime.fromtimestamp(profile['publicationDate'], timezone.utc).date()
    updated = datetime.fromtimestamp(profile['rowsUpdatedAt'], timezone.utc).date()
    columns = {column['fieldName']: column for column in profile['columns']}
    assert len(columns) == len(profile['columns'])
    cached_years = columns['year']['cachedContents']
    periods = {int(entry['item']): int(entry['count']) for entry in cached_years['top']}
    assert set(periods) == {edition - 3, edition - 2}
    total = sum(periods.values())
    assert total == int(cached_years['count']) == int(cached_years['non_null'])
    assert {entry['item'] for entry in columns['datasource']['cachedContents']['top']} == {'BRFSS'}
    measure_count = int(MEASURES.search(profile['description']).group(1))
    head = read_receipt(f'csv-{edition}')
    assert head['url'] == f'{DOMAIN}/api/v3/views/{identifier}/export.csv?accessType=DOWNLOAD'
    assert head['method'] == 'HEAD' and head['status'] == 200 and 'body' not in head
    headers = {name.lower(): value for name, value in head['headers'].items()}
    assert headers['content-length'] == '0' and headers['content-type'].startswith('text/csv')
    assert 'content-encoding' not in headers
    count_text = '; '.join(f'{year}: {count:,}' for year, count in sorted(periods.items()))
    row = (f'| {edition} [{identifier}]({url}) | {published} | {updated} | '
           f'{count_text} | {total:,} | {measure_count} | {len(columns)} |')
    return row, total, set(periods)


def main():
    """Validate both catalog searches and compare the rendered published inventory."""
    resources = county_results('catalog')
    assert resources == county_results('catalog-2026')
    table = list(TABLE_HEADER)
    counts = {}
    period_union = set()
    for edition, identifier in EDITIONS.items():
        row, count, periods = edition_row(edition, identifier, resources[edition])
        table.append(row)
        counts[edition] = count
        period_union.update(periods)
    assert sum(counts.values()) == 1_251_074
    assert max(counts, key=counts.get) == 2024 and counts[2024] == 240_886
    assert period_union == set(range(2017, 2024))
    rendered = '\n'.join(table)
    if sys.argv[1:] == ['--table']:
        print(rendered)
        return
    assert not sys.argv[1:], 'Usage: python3 validate_inventory.py [--table]'
    assert rendered in (DIRECTORY / 'supplement.md').read_text(encoding='utf-8')
    print('Validated six inventory lines against 8 original JSON bodies and 14 receipts.')
    print('Confirmed 1,251,074 rows, 2017–2023 survey years, and no documented file bytes.')


if __name__ == '__main__':
    main()
