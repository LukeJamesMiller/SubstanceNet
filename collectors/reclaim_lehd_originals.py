"""Reclaim a fully reconstructed LEHD year with published signed-out asset receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from reclaim_lehd_tables import ROW, PUBLISHED, REPOSITORY, git
from release_original import STAGING, REMOTE_CHECK, verify_release_original

DIRECTORY = REPOSITORY / ROW
ORIGINALS = STAGING / 'first-2025-12/originals'
PATTERN = re.compile(r'[a-z]{2}_od_(?:aux|main)_JT0[0-5]_\d{4}\.csv\.gz')
MANIFEST = 'manifest.json'


def checked_json(name, manifest):
    """Use the published manifest to authenticate a local metadata file."""
    raw = (DIRECTORY / name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == manifest['files'][name]
    return json.loads(raw)


def reclaim(year, apply):
    """Require full edition coverage and finish preflight before unlinking any file."""
    if not __debug__:
        raise RuntimeError('Reclamation requires enabled assertions')
    revision = git('rev-parse', PUBLISHED).decode().strip()
    manifest = json.loads(git('show', f'{revision}:{ROW}/{MANIFEST}'))
    tracked = set(git('ls-tree', '-r', '--name-only', revision, ROW).decode().splitlines())
    assets = checked_json(REMOTE_CHECK, manifest)['assets']
    folder = ORIGINALS / year
    assert folder.resolve(strict=True) == folder
    selected = {name for name in manifest['external_originals'] if name.endswith(f'_{year}.csv.gz')}
    assert selected and selected == {path.name for path in folder.iterdir()}
    eligible = {}
    parts = 0
    records = 0
    for name in sorted(selected):
        assert PATTERN.fullmatch(name)
        path = folder / name
        stat = path.lstat()
        assert path.resolve(strict=True) == path and path.is_file() and stat.st_nlink == 1
        sidecar = checked_json(name + '.sidecar.json', manifest)
        assert sidecar['file_name'] == name and STAGING / sidecar['staging_path'] == path
        verify_release_original(sidecar, manifest, DIRECTORY)
        asset = assets[name]
        assert asset == dict(name=name, size=stat.st_size, digest='sha256:' + sidecar['sha256'],
                             id=sidecar['release_asset_id'], browser_download_url=sidecar['asset_url'], state='uploaded')
        prefix = 'wide/' + name.removesuffix('.csv.gz') + '/'
        checks = checked_json(prefix + 'checks.json', manifest)
        assert checks['original'] == name and checks['source_sha256'] == sidecar['sha256']
        assert checks['reconstructed_csv_sha256'] == sidecar['publisher_checksum_decompressed_sha256']
        assert checks['records'] == sidecar['block_pair_records'] == sum(part['records'] for part in checks['parts'])
        for part in checks['parts']:
            relative = prefix + part['file']
            assert ROW + '/' + relative in tracked and manifest['files'][relative] == part['sha256']
        parts += len(checks['parts'])
        records += checks['records']
        eligible[path] = stat
    if apply:
        for path, stat in eligible.items():
            current = path.lstat()
            assert (current.st_dev, current.st_ino, current.st_ctime_ns) == (stat.st_dev, stat.st_ino, stat.st_ctime_ns)
            path.unlink()
        assert not any(folder.iterdir())
        for name in sorted(selected):
            verify_release_original(checked_json(name + '.sidecar.json', manifest), manifest, DIRECTORY)
    usage = shutil.disk_usage(folder)
    print(json.dumps(dict(year=year, applied=apply, published_revision=revision, originals=len(eligible),
                          reconstructed_records=records, published_parts=parts,
                          logical_bytes=sum(stat.st_size for stat in eligible.values()),
                          allocated_bytes=sum(stat.st_blocks * 512 for stat in eligible.values()),
                          volume_used_bytes=usage.used, volume_available_bytes=usage.free), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('year', choices=['2017', '2018', '2019'])
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    reclaim(args.year, args.apply)
