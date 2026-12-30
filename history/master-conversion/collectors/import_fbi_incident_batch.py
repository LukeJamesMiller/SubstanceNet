"""Coordinator utility: preflight and optionally register validated offline FBI incident candidates."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import NamedTemporaryFile

from census_gazetteer import save_json
from prepare_fbi_incident_batch import (
    MANIFEST, PLAN, ROW, child, digest, env_secrets, read_json, require, safe_json, snapshot_paths, verify_plan,
)


def copy_verified(source, target, expected):
    """Install with an atomic replacement only after the staged copy matches its receipt."""
    if target.exists():
        require(digest(target) == expected, f'Existing content differs: {target.name}')
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, prefix='.fbi-import-', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        shutil.copyfile(source, temporary)
        require(digest(temporary) == expected, f'Copy integrity failed: {target.name}')
        os.chmod(temporary, 0o644)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)


def replace_manifest(path, manifest):
    """Avoid leaving truncated JSON if a write is interrupted."""
    with NamedTemporaryFile(dir=path.parent, prefix='.fbi-manifest-', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        save_json(temporary, manifest)
        os.chmod(temporary, path.stat().st_mode & 0o777)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def install(repository, acquisition, output, *, apply):
    """Verify candidate bytes, then extend current manifests without rehashing other source files."""
    secrets = env_secrets()
    plan = safe_json(output, PLAN, secrets)
    verify_plan(repository, acquisition, output, plan, secrets)
    if not apply:
        print('Read-only preflight; no files installed.')
        return
    row, snapshot = snapshot_paths(repository, plan['snapshot'])
    row_manifest = row / MANIFEST
    snapshot_manifest = snapshot / MANIFEST
    source = read_json(row_manifest)
    all_sources = read_json(snapshot_manifest)
    require(source['snapshot'] == all_sources['snapshot'] == plan['snapshot'] and
            source['end_month'] == all_sources['end_month'], 'Manifest snapshot identity mismatch')
    # Bind unchanged row entries to the snapshot index without reading immutable originals again.
    additions = plan['row_manifest_additions']
    indexed_row = {name[len(ROW) + 1:]: checksum for name, checksum in all_sources['files'].items()
                   if name.startswith(f'{ROW}/') and name != f'{ROW}/{MANIFEST}'}
    existing_row = {name: checksum for name, checksum in source['files'].items() if name not in additions}
    require(existing_row == {name: checksum for name, checksum in indexed_row.items() if name not in additions},
            'Unchanged row entries disagree between source and snapshot indexes')
    # Permit a restart after candidate copies or either manifest update, not unrelated changes.
    roots = {'acquisition': acquisition, 'output': output}
    for name, identity in plan['files'].items():
        copy_verified(child(roots[identity['origin']], identity['path']), repository / name, identity['sha256'])
    source['files'].update(additions)
    source['files'] = dict(sorted(source['files'].items()))
    replace_manifest(row_manifest, source)
    all_sources['files'].update({f'{ROW}/{name}': checksum for name, checksum in additions.items()})
    all_sources['files'][f'{ROW}/{MANIFEST}'] = digest(row_manifest)
    replace_manifest(snapshot_manifest, all_sources)
    print(f'Installed {len(plan["files"])} files and indexed {len(additions)} candidate entries; nothing committed or published.')


def main():
    """Require explicit apply; the production worker uses only a private fixture for apply checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repository', type=Path)
    parser.add_argument('acquisition', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--apply', action='store_true', help='Coordinator only; serialize manifest writers before applying')
    args = parser.parse_args()
    install(args.repository.resolve(strict=True), args.acquisition.resolve(strict=True), args.output.resolve(strict=True),
            apply=args.apply)


if __name__ == '__main__':
    main()
