"""Index the verified local LEHD wide subtree without rereading payloads."""
import hashlib
import json
import sys
from pathlib import Path

from substancenet_master_catalog import atomic_json
from substancenet_master_parallel import sample_resources


def build(work):
    stage = work / 'lehd-portable'
    release = work / 'release'
    root = release / 'master/lehd-wide'
    receipt = stage / 'inventory.json'
    checked_at = receipt.stat().st_mtime_ns
    verified = json.loads(receipt.read_text())['files']
    manifest = root / 'bindings.json'
    raw = manifest.read_bytes()
    staged = json.loads((stage / "bindings.json").read_bytes())
    published = json.loads(raw)
    if staged.pop("state") != "staged" or published.pop("state") != "component_staged" or staged != published:
        raise ValueError('Release binding differs from verified staging')
    bindings = json.loads(raw)
    parts = {part['table_id']: part for part in bindings['parts']}
    if len(parts) != len(verified) or len(parts) != len(bindings['parts']):
        raise ValueError('Incomplete part binding')
    files = []
    for entry in verified + bindings['evidence']:
        relative = Path(entry['path'])
        src, dst = stage / relative, root / relative
        if relative.is_absolute() or '..' in relative.parts or dst.resolve() != dst or src.resolve() != src:
            raise ValueError(f'Invalid portable path: {relative}')
        if not dst.is_file() or dst.stat().st_size != entry['size_bytes']:
            raise ValueError(f'Missing or changed file: {relative}')
        if 'table_id' in entry:
            binding = parts.pop(entry['table_id'])
            if any(binding[k] != v for k, v in entry.items()):
                raise ValueError(f'Inconsistent binding: {relative}')
            if not src.samefile(dst) or dst.stat().st_mtime_ns > checked_at:
                raise ValueError(f'Payload no longer matches staging receipt: {relative}')
        else:
            with dst.open('rb') as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != entry['sha256']:
                    raise ValueError(f'Frozen evidence digest mismatch: {relative}')
        files.append(dict(path=dst.relative_to(release).as_posix(), sha256=entry['sha256'], size_bytes=entry['size_bytes']))
    files.append(dict(path=manifest.relative_to(release).as_posix(), sha256=hashlib.sha256(raw).hexdigest(), size_bytes=len(raw)))
    if len({f['path'] for f in files}) != len(files):
        raise ValueError('Duplicate inventory path')
    counts = dict(parts=len(verified), records=sum(p['records'] for p in verified),
                  bytes=sum(p['size_bytes'] for p in verified), files=len(files))
    atomic_json(root / 'inventory.json', dict(state='verified_local_subtree', input_revision=bindings['input_revision'],
                                             files=sorted(files, key=lambda f: f['path']), counts=counts))
    progress = json.loads((work / 'progress.json').read_text())
    progress.update(activity='Verified local LEHD wide subtree inventory', lehd_wide_inventory=counts)
    progress['resources'].update(sample_resources(work, [__import__('os').getpid()]))
    atomic_json(work / 'progress.json', progress)
    with (work / 'work-journal.txt').open('a') as stream:
        stream.write(f'\nLEHD local subtree inventory: {counts}; exact external original references retained, not package membership or full release validation.\n')
    print(counts)


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve())
