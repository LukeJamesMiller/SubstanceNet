"""Bounded CMS Provider of Services size receipts and offline storage accounting."""

import argparse
from collections import Counter
import csv
from datetime import datetime
from fractions import Fraction
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import mean
import sys

DIRECTORY = Path(__file__).resolve().parent
PREVIOUS = DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_c5757f3d645f'
EVIDENCE = DIRECTORY / 'evidence'
INVENTORY = DIRECTORY / 'storage-inventory.csv'
RESULTS = DIRECTORY / 'storage-totals.json'
MINIMUM_SCOPE = '2017-01-01'
AFTER_SCOPE = '2026-01-01'
PREDECESSOR = '2016-10-01'
ANNUAL_FAMILY = 'iqies'
COMPARISON = ('clia', '2025-01-01')
CSV_QUARTER_COUNTS = {'qies': 39, 'iqies': 12, 'clia': 39}
IN_SCOPE_COUNTS = {'qies': 30, 'iqies': 9, 'clia': 30}
ORDINARY_PART_BYTES = 90 * 1024 ** 2
ORDINARY_BLOB_LIMIT = 100 * 1024 ** 2
ILLUSTRATIVE_COUNTIES_PER_FAMILY_QUARTER = 3235
ILLUSTRATIVE_CSV_HEADER = 'family,quarter_start,county_code,record_count\n'
ILLUSTRATIVE_COUNT_DIGITS = 10
ASSET_LIMIT_BYTES = 2 * 1024 ** 3
ASSET_COUNT_LIMIT = 1000


def load_probe():
    """Reuse the original bounded HTTP and evidence verification code without writing to it."""
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location('previous_probe', PREVIOUS / 'probe.py')
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    return probe


PROBE = load_probe()


def get_inventory():
    """Rebuild the catalog pairing after validating provenance and exact title licenses."""
    inventory = PROBE.get_inventory(PROBE.verified_terms())
    retained = json.loads((PREVIOUS / 'catalog-inventory.json').read_bytes())
    assert inventory == retained
    assert {key: len(value['releases']) for key, value in inventory.items()} == CSV_QUARTER_COUNTS
    return inventory


def linked_receipts(directory):
    """Verify each retained resources receipt before indexing it by exact request address."""
    receipts = {}
    for metadata_path in sorted(directory.glob('*.json')):
        metadata = json.loads(metadata_path.read_bytes())
        if '/data-api/v1/dataset-resources/' not in metadata['url']:
            assert directory != EVIDENCE, metadata_path.name
            continue
        assert metadata['method'] == 'GET'
        assert metadata['url'].startswith('https://data.cms.gov/data-api/v1/dataset-resources/')
        retrieved = datetime.fromisoformat(metadata['retrieved_utc'])
        assert retrieved.utcoffset().total_seconds() == 0
        assert not PROBE.CREDENTIAL_PATTERN.search(metadata_path.read_bytes())
        if metadata['saved_body'] is not None:
            body_path = directory / metadata['saved_body']
            body = body_path.read_bytes()
            public_integrity = metadata.get('sanitization', metadata)
            assert len(body) == public_integrity['bytes'] <= PROBE.MAX_BYTES
            assert sha256(body).hexdigest() == public_integrity['sha256']
            assert sha256(body).hexdigest() == metadata['sha256'] or 'sanitization' in metadata
            assert not PROBE.CREDENTIAL_PATTERN.search(body)
        else:
            body = None
        assert metadata['url'] not in receipts
        receipts[metadata['url']] = (metadata, metadata_path, body)
    return receipts


def request_plan(inventory, prior_receipts):
    """Prioritize sizing an illustrative annual filter and all iQIES files within 24 requests."""
    requests = []
    for family, info in inventory.items():
        for period, pair in sorted(info['releases'].items()):
            if not MINIMUM_SCOPE <= period < AFTER_SCOPE:
                continue
            if not (period.endswith('-10-01') or family == ANNUAL_FAMILY or (family, period) == COMPARISON):
                continue
            url = pair['CSV']['resourcesAPI']
            if url not in prior_receipts:
                requests.append((f'{family}-{period}', url))
    assert len(requests) == PROBE.MAX_REQUESTS
    assert len({url for label, url in requests}) == len(requests)
    return requests


def request_metadata(requests, budget):
    """Request only unknown catalogued resource metadata. Stop this host on an access failure."""
    PROBE.EVIDENCE = EVIDENCE
    existing = linked_receipts(EVIDENCE)
    assert all(metadata.get('status') == 200 and 'error' not in metadata
               for metadata, metadata_path, body in existing.values()), 'Prior host failure; no automatic retry'
    remaining = [item for item in requests if item[1] not in existing]
    for label, address in remaining[:budget]:
        PROBE.fetch(label, address)
        metadata = json.loads((EVIDENCE / f'{label}.json').read_bytes())
        assert metadata.get('status') == 200 and 'error' not in metadata, f'{label}: stop after recorded error'
        assert 'application/json' in metadata['headers'].get('Content-Type', ''), f'{label}: non-JSON metadata'


def size_row(family, period, release, receipts):
    """Match a dated receipt to its exact catalog CSV URL and retain unknown size states."""
    csv_release = release['CSV']
    row = {
        'family': family, 'quarter_start': period, 'observation_interval': csv_release['temporal'],
        'catalog_modified': csv_release['modified'], 'original_publication_date': '',
        'scope': 'in-period observation' if MINIMUM_SCOPE <= period < AFTER_SCOPE else
        ('candidate predecessor quarter' if period == PREDECESSOR else 'outside period'),
        'csv_url': csv_release['downloadURL'], 'record_api': release['API']['accessURL'],
        'resources_url': csv_release['resourcesAPI'], 'advertised_bytes': None,
        'size_status': 'no receipt', 'receipt': '', 'resource_label': '',
    }
    receipt = receipts.get(row['resources_url'])
    if receipt is None:
        return row
    metadata, path, body = receipt
    row['receipt'] = str(path.relative_to(DIRECTORY.parents[2]))
    if metadata.get('status') != 200 or 'error' in metadata:
        row['size_status'] = 'request failed'
        return row
    assert 'application/json' in metadata['headers'].get('Content-Type', '')
    data = json.loads(body)
    assert data['meta']['success'] is True and data['links']['self']['href'] == row['resources_url']
    matches = [item for item in data['data'] if item.get('downloadURL') == row['csv_url']]
    if not matches:
        row['size_status'] = 'catalog CSV absent in receipt'
        return row
    assert len(matches) == 1
    size = matches[0]['fileSize']
    assert type(size) is int and size > 0
    row.update(advertised_bytes=size, size_status='exact CMS metadata', resource_label=matches[0]['name'])
    return row


def metrics(rows):
    """Report known sums and planning estimates separately; no missing size is encoded as zero."""
    sizes = [row['advertised_bytes'] for row in rows if row['advertised_bytes'] is not None]
    known = sum(sizes)
    splits = sum((size + ORDINARY_PART_BYTES - 1) // ORDINARY_PART_BYTES for size in sizes)
    return {'listed_csvs': len(rows), 'sized_csvs': len(sizes), 'unsized_csvs': len(rows) - len(sizes),
            'advertised_known_bytes': known, 'largest_known_bytes': max(sizes, default=None),
            'known_90_MiB_git_parts': splits,
            'known_files_over_ordinary_git_blob_limit': sum(size > ORDINARY_BLOB_LIMIT for size in sizes),
            'known_files_below_release_asset_limit': sum(size < ASSET_LIMIT_BYTES for size in sizes)}


def estimate(period_rows):
    """Impute only for planning, using each family and period-era mean of checked files."""
    aggregate = Fraction(0)
    strata = []
    for family in IN_SCOPE_COUNTS:
        groups = {}
        for row in period_rows:
            if row['family'] == family:
                era = '2025' if row['quarter_start'].startswith('2025') else '2017–2024'
                groups.setdefault(era, []).append(row)
        for era, rows in sorted(groups.items()):
            facts = metrics(rows)
            sizes = [row['advertised_bytes'] for row in rows if row['advertised_bytes'] is not None]
            if not sizes:
                return [], None
            advertised_average = mean(map(Fraction, sizes))
            modeled = advertised_average * facts['listed_csvs']
            aggregate += modeled
            strata.append(dict(facts, family=family, observation_era=era, planning_bytes=round(modeled)))
    return strata, round(aggregate)


def validate_and_write(inventory, prior, requests):
    """Rebuild the evidence inventory and compute storage comparisons without network access."""
    new = linked_receipts(EVIDENCE)
    assert len(new) <= PROBE.MAX_REQUESTS and set(new).issubset({url for label, url in requests})
    times = sorted(datetime.fromisoformat(metadata['retrieved_utc']) for metadata, path, body in new.values())
    assert all((second - first).total_seconds() >= 10 for first, second in zip(times, times[1:]))
    assert len(prior) == 10 and set(prior).isdisjoint(new)
    rows = []
    for family, info in inventory.items():
        for period, release in sorted(info['releases'].items()):
            rows.append(size_row(family, period, release, prior | new))
    assert len({row['csv_url'] for row in rows}) == len(rows) == 90
    assert len({row['resources_url'] for row in rows}) == len(rows)
    in_period = [row for row in rows if row['scope'] == 'in-period observation']
    assert Counter(row['family'] for row in in_period) == IN_SCOPE_COUNTS
    baseline = [row for row in rows if row['scope'] == 'candidate predecessor quarter']
    assert len(baseline) == 2
    annual = [row for row in in_period if row['quarter_start'].endswith('-10-01')]
    omitted_by_annual = [row for row in in_period if row not in annual]
    modified_in_scope = [row for row in in_period if MINIMUM_SCOPE <= row['catalog_modified'] < AFTER_SCOPE]
    assert len(annual) == 21 and len(omitted_by_annual) == 48
    assert len(in_period) < ASSET_COUNT_LIMIT
    strata, projected = estimate(in_period)
    illustration_rows = len(in_period) * ILLUSTRATIVE_COUNTIES_PER_FAMILY_QUARTER
    # Family, ISO date, county code, count, three commas and a line feed.
    longest_family = max(map(len, IN_SCOPE_COUNTS))
    example_line_size = longest_family + len(MINIMUM_SCOPE) + 5 + ILLUSTRATIVE_COUNT_DIGITS + 4
    assert example_line_size == 34
    totals = {
        'new_metadata_requests': len(new), 'retained_metadata_receipts': len(prior),
        'all_catalogued': metrics(rows), 'in_period_observation': metrics(in_period),
        'candidate_predecessor_quarters': metrics(baseline),
        'catalog_modified_in_period_among_observations_in_period_not_publication_date': metrics(modified_in_scope),
        'annual_filter': metrics(annual), 'annual_filter_omits': metrics(omitted_by_annual),
        'illustrative_aggregation_not_observations': {
            'assumed_county_codes_per_family_quarter': ILLUSTRATIVE_COUNTIES_PER_FAMILY_QUARTER,
            'family_quarters': len(in_period), 'illustrative_rows': illustration_rows,
            'illustrative_max_ascii_csv_bytes': len(ILLUSTRATIVE_CSV_HEADER) + illustration_rows * example_line_size,
        },
        'family_in_period': {}, 'strata_for_planning_estimate_only': strata,
        'planning_csv_bytes_not_a_measurement': projected,
    }
    totals['annual_filter_family'] = {}
    totals['catalog_modified_in_period_family'] = {}
    for family in IN_SCOPE_COUNTS:
        totals['annual_filter_family'][family] = metrics([row for row in annual if row['family'] == family])
        totals['catalog_modified_in_period_family'][family] = metrics(
            [row for row in modified_in_scope if row['family'] == family]
        )
        totals['family_in_period'][family] = metrics([row for row in in_period if row['family'] == family])
    with INVENTORY.open('w', encoding='utf-8', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    RESULTS.write_text(json.dumps(totals, indent=2) + '\n')
    print(f'Validated {len(prior)} retained and {len(new)} new receipt(s); '
          f'{len(rows)} catalog CSV/API pairs, {len(in_period)} in-period quarters across the three families.')
    print(f'Sized in-period CSVs: {totals["in_period_observation"]["sized_csvs"]}. '
          f'No CSV data requested by this program. See {RESULTS.name}.')


def main():
    """Validate offline by default; explicitly opt into capped metadata requests."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=int, choices=range(PROBE.MAX_REQUESTS + 1), default=0)
    args = parser.parse_args()
    inventory = get_inventory()
    prior = linked_receipts(PREVIOUS / 'evidence')
    requests = request_plan(inventory, prior)
    if args.request:
        request_metadata(requests, args.request)
    validate_and_write(inventory, prior, requests)


if __name__ == '__main__':
    main()
