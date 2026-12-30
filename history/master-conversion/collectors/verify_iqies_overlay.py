"""Verify a real private integration bundle against its before/after checkout state."""
import argparse
from pathlib import Path

from iqies_q032 import ROOT, ROW, ROW_REL, MANIFEST, FILES, INTEGRATION, digest, git, read_json
from release_original import verify_release_original


def verify(bundle, applied):
    """Check exact payload roster, safe paths, checkout state and source/parent indexes."""
    plan = read_json(bundle / INTEGRATION)
    directory = bundle / FILES
    assert {path.relative_to(directory).as_posix() for path in directory.rglob('*') if path.is_file()} == plan['files'].keys()
    head = git('rev-parse', 'HEAD').decode().strip()
    assert head == plan['base'], 'Run both checks before committing; regenerate overlay if the base advanced'
    for name, match in plan['files'].items():
        relative = Path(name)
        assert not relative.is_absolute() and '..' not in relative.parts
        path = directory / relative
        assert path.resolve().is_relative_to(directory.resolve()) and digest(path) == match['after'], name
        target = ROOT / relative
        assert target.resolve().is_relative_to(ROOT)
        observed = digest(target) if target.is_file() else None
        assert observed == match['after' if applied else 'before'], name
    row_path = ROW_REL / MANIFEST
    snapshot_path = ROW_REL.parent / MANIFEST
    row = read_json(directory / row_path)
    snapshot = read_json(directory / snapshot_path)
    assert snapshot['files'][f'{ROW}/{MANIFEST}'] == digest(directory / row_path)
    affected = {name.removeprefix(ROW + '/'): checksum for name, checksum in snapshot['files'].items()
                if name.startswith(ROW + '/')}
    assert affected == dict(row['files'], **{MANIFEST: digest(directory / row_path)})
    observed_files = {path.relative_to(ROOT / ROW_REL).as_posix()
                      for path in (ROOT / ROW_REL).rglob('*') if path.is_file()}
    observed_files.update(path.relative_to(directory / ROW_REL).as_posix()
                          for path in (directory / ROW_REL).rglob('*') if path.is_file())
    assert observed_files == set(row['files']) | {MANIFEST}
    for name, checksum in row['files'].items():
        path = directory / ROW_REL / name
        if not path.is_file():
            path = ROOT / ROW_REL / name
        assert digest(path) == checksum, name
    # Recheck Release identities for sidecars changed by this bundle.
    for name in plan['files']:
        path = Path(name)
        if path.parent == ROW_REL and path.name.endswith('.sidecar.json'):
            record = read_json(directory / path)
            if 'release_asset_id' in record:
                verify_release_original(record, row, directory / ROW_REL)
    print(len(plan['files']), 'bundle paths verified; row 29 and parent index agree;',
          'post-copy check' if applied else 'pre-copy check')


def main():
    """Choose which checkout state to check without changing it."""
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--applied', action='store_true')
    options = parser.parse_args()
    verify(options.bundle, options.applied)


if __name__ == '__main__':
    main()
