"""Verify the integrated LEHD subtree without publishing partial coverage."""
import hashlib
import json
import sys
from pathlib import Path

from substancenet_master_catalog import atomic_json


def verify(work):
    src = work / 'lehd-portable'
    release = work / 'release'
    dst = release / 'master/lehd-wide'
    bundle = json.loads((src / 'bindings.json').read_text())
    candidates = json.loads((work / 'lehd-current-crosswalk.json').read_text())['bindings']
    inventory = json.loads((src / 'inventory.json').read_text())['files']
    expected = {b['table_id']: b for b in candidates}
    if len(expected) != len(candidates) or len(expected) != len(inventory):
        raise ValueError('Crosswalk cardinality mismatch')
    for p in inventory:
        b = expected.pop(p['table_id'])
        if b['state'] != 'verified_reuse_candidate' or any(b[k] != p[k] for k in ('asset_id', 'records')) or b['path'] != 'master/lehd-wide/' + p['path']:
            raise ValueError(f'Inconsistent LEHD candidate: {p["table_id"]}')
    files = []
    for entry in [*inventory, *bundle['evidence'], {'path': 'bindings.json'}]:
        relative = Path(entry['path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError(f'Unsafe path: {relative}')
        source, target = src / relative, dst / relative
        if source.is_symlink() or not source.is_file() or target.is_symlink():
            raise ValueError(f'Unexpected payload type: {relative}')
        size = source.stat().st_size
        if size != entry.get('size_bytes', size):
            raise ValueError(f'Payload size changed: {relative}')
        digest = entry.get('sha256') or hashlib.sha256(source.read_bytes()).hexdigest()
        if relative == Path('bindings.json'):
            data = target.read_bytes()
            if json.loads(data) != (bundle | {'state': 'component_staged'}):
                raise ValueError('Conflicting release bindings')
            size, digest = len(data), hashlib.sha256(data).hexdigest()
        elif not target.samefile(source):
            raise ValueError(f'Conflicting release payload: {target}')
        files.append(dict(path=target.relative_to(release).as_posix(), size_bytes=size, sha256=digest))
    existing = json.loads((dst / 'inventory.json').read_text())
    if existing['input_revision'] != bundle['input_revision'] or sorted(existing['files'], key=lambda f: f['path']) != sorted(files, key=lambda f: f['path']):
        raise ValueError('Release subset inventory mismatch')
    summary = dict(parts=len(inventory), files=len(files), bytes=sum(f['size_bytes'] for f in files))
    progress = json.loads((work / 'progress.json').read_text())
    progress['lehd_release_subset'] = summary
    atomic_json(work / 'progress.json', progress)
    print(summary)


if __name__ == '__main__':
    verify(Path(sys.argv[1]).resolve())
