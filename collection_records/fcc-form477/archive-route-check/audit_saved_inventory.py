#!/usr/bin/env python3
"""Summarize the coverage of the saved official FCC catalog and release profiles."""
import hashlib
import json
from pathlib import Path

REPOSITORY = Path('/home/substancenet/SubstanceNet')
CATALOG = Path('access_test/row_50/research_20261203T022819Z-35c5d659_04bab0d9fa1c/evidence/opendata-catalog.body')
INVENTORY = Path('collection_records/fcc-form477/2017-06/inventory.json')
OUTPUT = Path('saved-inventory-audit.json')
TITLE_PREFIX = 'Fixed Broadband Deployment Data:'


def source_bytes(path):
    """Read existing evidence without editing the checkout."""
    return (REPOSITORY / path).read_bytes()


def main():
    """Match every catalog deployment entry against the saved release inventory."""
    catalog_raw = source_bytes(CATALOG)
    inventory_raw = source_bytes(INVENTORY)
    catalog = json.loads(catalog_raw)
    inventory = json.loads(inventory_raw)
    catalog_entries = {}
    for dataset in catalog['dataset']:
        if dataset['title'].startswith(TITLE_PREFIX):
            catalog_entries[dataset['identifier'].rsplit('/', 1)[1]] = dataset
    if len(catalog_entries) != 14 or set(catalog_entries) != {release['id'] for release in inventory['releases']}:
        raise ValueError('Catalog deployment entries differ from the saved 14-edition release inventory')
    observed_releases = []
    for release in inventory['releases']:
        dataset = catalog_entries[release['id']]
        distributions = [entry['downloadURL'] for entry in dataset['distribution']]
        if release['bulk_csv'] not in distributions:
            raise ValueError(f'Catalog original export absent for {release["id"]}')
        observed_releases.append({'id': release['id'], 'title': dataset['title'],
                                  'observation_date': release['observation_date'],
                                  'catalog_issue_date': dataset['issued'],
                                  'cached_rows': release['cached_rows'],
                                  'distribution_urls': distributions})
    audit = {'catalog_evidence_path': CATALOG.as_posix(), 'catalog_sha256': hashlib.sha256(catalog_raw).hexdigest(),
             'release_inventory_path': INVENTORY.as_posix(), 'release_inventory_sha256': hashlib.sha256(inventory_raw).hexdigest(),
             'catalog_total_entries': len(catalog['dataset']), 'catalog_form477_deployment_editions': len(observed_releases),
             'releases': observed_releases}
    OUTPUT.write_text(json.dumps(audit, indent=2) + '\n', encoding='utf-8')
    print(f'{OUTPUT}: {len(observed_releases)} matched Form 477 editions out of {len(catalog["dataset"])} catalog entries')


if __name__ == '__main__':
    main()
