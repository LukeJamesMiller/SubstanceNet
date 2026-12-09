"""Register an independently reconstructed QCEW partition after checking its source interval."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile

from parse_qcew_area import PRIVATE, ROW, SNAPSHOTS, digest, index, quantities, save_json

HASH_LIST = 'partition-hashes.json'
MANIFEST = 'manifest.json'
CHECK_SUFFIX = '-checks.json'
PART_SUFFIXES = (CHECK_SUFFIX, '-context.csv.gz', '-values.csv.gz')


def register(label, work):
    """Reject skipped or overlapping members, changed input, oversized parts and partial output."""
    destination = SNAPSHOTS / label / ROW
    manifest = json.loads((destination / MANIFEST).read_bytes())
    hashes = json.loads((work / HASH_LIST).read_bytes())
    check_file, = work.glob('*'+CHECK_SUFFIX)
    checks = json.loads(check_file.read_bytes())
    prefix = check_file.name.removesuffix(CHECK_SUFFIX)
    expected = {prefix+suffix for suffix in PART_SUFFIXES}
    assert set(hashes) == expected
    for name in sorted(expected):
        part = work / name
        assert not part.is_symlink() and part.stat().st_size < 100_000_000
        assert digest(part) == hashes[name] and not (destination / name).exists()
    release, = [name for name, source in manifest['external_originals'].items()
                if source['sha256'] == checks['source_sha256'] and name.endswith('.zip')]
    _, layout = quantities()
    assert layout['sha256'] == checks['layout_sha256']
    source = manifest['external_originals'][release]
    with zipfile.ZipFile(PRIVATE / source['drive_file_id'] / release) as archive:
        inventory = [name for name in archive.namelist() if name.endswith('.csv')]
    assert len(inventory) == checks['archive_csv_members']
    registered = []
    for record in sorted(destination.glob(release[:4]+'-part-*'+CHECK_SUFFIX)):
        registered.extend(json.loads(record.read_bytes())['members'])
    assert prefix == f'{release[:4]}-part-{len(registered):05}'
    assert checks['members'] and (registered + checks['members']) == inventory[:len(registered)+len(checks['members'])]
    assert checks['source_rows'] == sum(checks['quarter_counts'].values()) == sum(checks['area_counts'].values())
    assert sum(checks['cell_flags'].values()) == checks['long_cells']
    for name in sorted(expected):
        shutil.copyfile(work / name, destination / name)
    manifest['files'].update(hashes)
    save_json(destination / MANIFEST, manifest)
    index(label, ROW)
    print(prefix, len(registered)+len(checks['members']), 'of',len(inventory),'members registered')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('partition', type=Path)
    arguments = parser.parse_args()
    register(arguments.snapshot, arguments.partition)
