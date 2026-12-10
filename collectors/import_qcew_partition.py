"""Register contiguous reconstructed QCEW partitions in one incremental index update."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile

from parse_qcew_area import PRIVATE, ROW, SNAPSHOTS, digest, quantities, save_json

HASH_LIST = 'partition-hashes.json'
MANIFEST = 'manifest.json'
CHECK_SUFFIX = '-checks.json'
PART_SUFFIXES = (CHECK_SUFFIX, '-context.csv.gz', '-values.csv.gz')
SIZE_LIMIT = 100_000_000


def register(label, partitions):
    """Preflight all additions against the two manifests and the native member order."""
    root = SNAPSHOTS / label
    destination = root / ROW
    manifest = json.loads((destination / MANIFEST).read_bytes())
    snapshot = json.loads((root / MANIFEST).read_bytes())
    assert manifest['snapshot'] == snapshot['snapshot'] == label
    assert manifest['end_month'] == snapshot['end_month']
    indexed = {name.removeprefix(ROW+'/'): checksum for name, checksum in snapshot['files'].items() if name.startswith(ROW+'/')}
    assert indexed.pop(MANIFEST) == digest(destination / MANIFEST)
    assert indexed == manifest['files']
    assert set(indexed) | {MANIFEST} == {path.name for path in destination.iterdir() if path.is_file()}
    _, layout = quantities()
    additions = {}
    intervals = {}
    for work in partitions:
        hashes = json.loads((work / HASH_LIST).read_bytes())
        check_file, = work.glob('*' + CHECK_SUFFIX)
        checks = json.loads(check_file.read_bytes())
        prefix = check_file.name.removesuffix(CHECK_SUFFIX)
        suffixes = PART_SUFFIXES
        if 'representation' in checks:
            assert checks['representation'] == 'wide-parquet-v1'
            assert len(checks['member_rows']) == len(checks['members'])
            assert sum(checks['member_rows']) == checks['source_rows']
            assert checks['reconstructed_fields'] == 47 * checks['source_rows']
            assert checks['long_cells'] == 32 * checks['source_rows']
            suffixes = (CHECK_SUFFIX, '-wide.parquet')
        expected = {prefix + suffix for suffix in suffixes}
        assert set(hashes) == expected and checks['layout_sha256'] == layout['sha256']
        release, = [name for name, source in manifest['external_originals'].items()
                    if source['sha256'] == checks['source_sha256'] and name.endswith('.zip')]
        if release not in intervals:
            source = manifest['external_originals'][release]
            with zipfile.ZipFile(PRIVATE / source['drive_file_id'] / release) as archive:
                inventory = [name for name in archive.namelist() if name.endswith('.csv')]
            registered = []
            for record in sorted(destination.glob(release[:4]+'-part-*'+CHECK_SUFFIX)):
                registered.extend(json.loads(record.read_bytes())['members'])
            assert registered == inventory[:len(registered)]
            intervals[release] = inventory, len(registered)
        inventory, start = intervals[release]
        end = start + len(checks['members'])
        assert len(inventory) == checks['archive_csv_members']
        assert prefix == f'{release[:4]}-part-{start:05}'
        assert start < end and checks['members'] == inventory[start:end]
        assert checks['source_rows'] == sum(checks['quarter_counts'].values()) == sum(checks['area_counts'].values())
        assert checks['long_cells'] == sum(checks['cell_flags'].values())
        intervals[release] = inventory, end
        for name in sorted(expected):
            part = work / name
            assert name not in additions and not (destination / name).exists()
            assert not part.is_symlink() and part.stat().st_size < SIZE_LIMIT
            assert digest(part) == hashes[name]
            additions[name] = part, hashes[name]
    # Unchanged entries retain the hashes from their earlier verified registration.
    assert additions
    for name, (part, checksum) in additions.items():
        shutil.copyfile(part, destination / name)
        assert digest(destination / name) == checksum
        manifest['files'][name] = checksum
        snapshot['files'][ROW+'/'+name] = checksum
    save_json(destination / MANIFEST, manifest)
    snapshot['files'][ROW+'/'+MANIFEST] = digest(destination / MANIFEST)
    save_json(root / MANIFEST, snapshot)
    for release, (inventory, end) in intervals.items():
        print(release, end, 'of', len(inventory), 'members registered')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('partitions', type=Path, nargs='+')
    arguments = parser.parse_args()
    register(arguments.snapshot, arguments.partitions)
