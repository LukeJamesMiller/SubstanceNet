"""Register one private batch of reconstructed native LEHD tables without revisiting other editions."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from census_gazetteer import SNAPSHOTS, save_json

ROW = 'row_56'
MANIFEST = 'manifest.json'
COLUMNS = 'w_geocode h_geocode S000 SA01 SA02 SA03 SE01 SE02 SE03 SI01 SI02 SI03 createdate'.split()
PREFIX = re.compile(r'[a-z]{2}_od_(aux|main)_JT0[0-5]_[0-9]{4}')
PROGRAM = Path(__file__).with_name('lehd_wide.py')


def digest(path):
    """Hash the exact file to be indexed."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def register(label, batch):
    """Verify sidecar links, file rosters, contiguous part numbers, row counts and digests."""
    snapshot = SNAPSHOTS / label
    directory = snapshot / ROW
    source = json.loads((directory / MANIFEST).read_bytes())
    index = json.loads((snapshot / MANIFEST).read_bytes())
    assert source['snapshot'] == index['snapshot'] == label
    registered = {key.removeprefix(ROW + '/'): value for key, value in index['files'].items() if key.startswith(ROW + '/')}
    assert registered.pop(MANIFEST) == digest(directory / MANIFEST) and registered == source['files']
    additions = {}
    for record in sorted(batch.glob('*/checks.json')):
        assert record.resolve(strict=True) == record and not record.is_relative_to(SNAPSHOTS.parent)
        prefix = record.parent.name
        assert PREFIX.fullmatch(prefix)
        checks = json.loads(record.read_bytes())
        name = prefix + '.csv.gz'
        assert checks['original'] == name and checks['parser_sha256'] == digest(PROGRAM)
        sidecar = directory / (name + '.sidecar.json')
        assert digest(sidecar) == registered[sidecar.name]
        receipt = json.loads(sidecar.read_bytes())
        assert source['external_originals'][name]['sha256'] == receipt['sha256'] == checks['source_sha256']
        assert checks['reconstructed_csv_sha256'] == receipt['publisher_checksum_decompressed_sha256']
        assert checks['fields'] == COLUMNS and checks['records'] == receipt['block_pair_records']
        assert checks['suppression_markers'] == checks['missing_cells'] == 0
        assert checks['parts'] and sum(part['records'] for part in checks['parts']) == checks['records']
        files = {record.name: digest(record)}
        for ordinal, part in enumerate(checks['parts']):
            assert part['file'] == f'part-{ordinal:04d}.parquet'
            path = record.parent / part['file']
            assert path.resolve(strict=True) == path and 0 < path.stat().st_size == part['bytes'] < 100_000_000
            assert digest(path) == part['sha256']
            files[path.name] = part['sha256']
        assert set(files) == {item.name for item in record.parent.iterdir()}
        for filename, checksum in files.items():
            relative = str(Path('wide', prefix, filename))
            assert relative not in registered and not (directory / relative).exists()
            additions[relative] = record.parent / filename, checksum
    assert additions
    for relative, (path, checksum) in additions.items():
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        assert digest(target) == checksum
        source['files'][relative] = checksum
        index['files'][ROW + '/' + relative] = checksum
    save_json(directory / MANIFEST, source)
    index['files'][ROW + '/' + MANIFEST] = digest(directory / MANIFEST)
    save_json(snapshot / MANIFEST, index)
    print(len(additions), 'files registered')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('batch', type=Path)
    arguments = parser.parse_args()
    register(arguments.snapshot, arguments.batch.resolve(strict=True))
