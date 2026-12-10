#!/usr/bin/env python3
"""Build a local row 29 queue from retained CMS records without network requests."""
import csv
import json
from pathlib import Path
import sys

STORAGE_INDEX = Path('access_test/row_29/research_20261203T193537Z-9fe6a610_33c6f4b00351/storage-inventory.csv')
SNAPSHOT_MANIFEST = Path('snapshots/first-2025-12/row_29/manifest.json')
NBER_LANDING = 'https://www.nber.org/research/data/provider-services-files'
GAP_STARTS = tuple(f'{year}-{month:02}-01' for year in (2017, 2018) for month in (1, 4, 7))
OUTPUT_FILE = Path('recovery-queue.csv')
FIELDS = ('family', 'quarter_start', 'observation_interval', 'publisher_catalog_modified',
          'original_publication_date', 'cms_csv_url', 'cms_size_metadata_url',
          'cms_advertised_bytes', 'published_asset_url', 'status', 'next_step')


def main():
    """Check source identities and emit missing historical priorities and existing CMS routes."""
    repository = Path(sys.argv[1])
    with (repository / STORAGE_INDEX).open(newline='') as storage_file:
        inventory = list(csv.DictReader(storage_file))
    originals = json.loads((repository / SNAPSHOT_MANIFEST).read_text())['external_originals']
    assets = {entry['source_address']: entry for entry in originals.values()}
    dated = [row for row in inventory if row['scope'] == 'in-period observation']
    family_quarters = {(row['family'], row['quarter_start']) for row in dated}
    missing = {(family, quarter) for family in ('qies', 'clia') for quarter in GAP_STARTS}
    assert len(dated) == len(family_quarters) == 69
    assert len({row['csv_url'] for row in dated}) == 69
    assert len(originals) == len(assets) == 3
    assert assets.keys() <= {row['csv_url'] for row in dated}
    assert not missing.intersection(family_quarters)
    sized = [row for row in dated if row['advertised_bytes']]
    assert len(sized) == 29
    advertised = sum(int(row['advertised_bytes']) for row in sized)
    assert advertised == 3_203_754_769
    published = sum(entry['file_bytes'] for entry in assets.values())
    assert published == 352_767_462

    with OUTPUT_FILE.open('w', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=FIELDS)
        writer.writeheader()
        for family, quarter in sorted(missing, key=lambda item: (item[1], item[0])):
            writer.writerow({'family': family, 'quarter_start': quarter,
                             'status': 'absent from retained CMS catalog; NBER not verified',
                             'next_step': f'Inventory native originals at {NBER_LANDING} after restoration'})
        for row in sorted(dated, key=lambda entry: (entry['quarter_start'], entry['family'])):
            asset = assets.get(row['csv_url'])
            if asset:
                assert asset['file_bytes'] == int(row['advertised_bytes'])
                status = 'published in snapshot manifest'
                next_step = 'No redundant archive capture needed'
            elif row['family'] == 'qies' and row['quarter_start'] == '2025-07-01':
                status = 'listed; CMS bulk HTTP 429 in prior collection'
                next_step = 'Leave unchanged route idle; evaluate proven native archive alternative'
            elif row['family'] == 'qies' and row['quarter_start'] == '2025-01-01':
                status = 'listed; QIES resource has CLIA filename and methodology'
                next_step = 'Verify family against dated QIES record API and dictionary before use'
            else:
                status = 'listed; no snapshot publication recorded in this manifest'
                next_step = 'Check staging first; use CMS size metadata for unsized files and continue approved CMS collection'
            writer.writerow({'family': row['family'], 'quarter_start': row['quarter_start'],
                             'observation_interval': row['observation_interval'],
                             'publisher_catalog_modified': row['catalog_modified'],
                             'original_publication_date': row['original_publication_date'],
                             'cms_csv_url': row['csv_url'], 'cms_size_metadata_url': row['resources_url'],
                             'cms_advertised_bytes': row['advertised_bytes'],
                             'published_asset_url': asset['asset_url'] if asset else '',
                             'status': status, 'next_step': next_step})
    print(f'{len(missing)} catalog gaps; {len(dated)} cataloged in period; {len(sized)} sized, '
          f'{advertised} advertised bytes; {len(assets)} published, {published} bytes; '
          f'{advertised - published} known advertised bytes not yet published')


if __name__ == '__main__':
    main()
