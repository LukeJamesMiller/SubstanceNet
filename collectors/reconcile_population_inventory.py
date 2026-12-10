"""Cross-reference the first population snapshot without comparing releases or reading data cells."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / 'snapshots/first-2025-12/row_02'
LISTINGS = ROOT / 'collectors/evidence/population'
OUTPUT = ROOT / 'collection_records/census-population/reconciliation.json'
SIDECAR = '.sidecar.json'
ADDRESS_LISTS = ('grouped-age.json', 'single-age.json', 'municipio-and-intercensal.json')
UPDATE = 'https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/totals/co-est2020.csv'


def reconcile():
    """Match each registered original to its derived file or partitions and check the saved URL inventories."""
    manifest = json.loads((DIRECTORY / 'manifest.json').read_text())
    files = manifest['files']
    splits = manifest['split_originals']
    addresses = set()
    outputs = set()
    groups = Counter()
    total_bytes = 0
    for sidecar in sorted(DIRECTORY.glob('*' + SIDECAR)):
        record = json.loads(sidecar.read_text())
        name = record['file_name']
        assert sidecar.name == name + SIDECAR and sidecar.name in files
        assert record['sha256'] == splits.get(name, files.get(name))
        assert record['source_address'] not in addresses
        addresses.add(record['source_address'])
        total_bytes += record['file_bytes']
        groups[record['collector']['path']] += 1
        stem = Path(name).stem
        candidates = list(DIRECTORY.glob(stem + '-from-*.tsv.gz'))
        if candidates:
            # The joint demographic parser writes one file per 25,000 native rows.
            profile = json.loads((DIRECTORY / (stem + '-issues.json')).read_text())
            assert profile['source_sha256'] == record['sha256']
            expected = {f'{stem}-from-{start:07d}.tsv.gz' for start in range(1, profile['records'] + 1, 25000)}
            assert expected == {part.name for part in candidates}
        else:
            candidates = list(DIRECTORY.glob(stem + '.long.csv*'))
            assert len(candidates) == 1, name
        for path in candidates:
            assert path.name in files and path.name not in outputs
            outputs.add(path.name)
    registered_tables = {name for name in files if name.endswith(('.long.csv', '.long.csv.gz', '.tsv.gz'))}
    assert outputs == registered_tables
    listings = {}
    for name in ADDRESS_LISTS:
        listed = set()
        for entry in json.loads((LISTINGS / name).read_text()):
            listed.update(entry['files'] if 'files' in entry else [entry['address']])
        assert listed <= addresses, name
        listings[name] = len(listed)
    result = dict(originals=len(addresses), original_bytes=total_bytes, registered_derived_files=len(outputs),
                  originals_by_collector=dict(sorted(groups.items())), verified_addresses_by_saved_list=listings,
                  separate_april_2020_estimates_address=UPDATE, separate_april_2020_estimates_registered=UPDATE in addresses)
    OUTPUT.write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    reconcile()
