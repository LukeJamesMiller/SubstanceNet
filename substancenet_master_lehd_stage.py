"""Stage verified LEHD payloads with portable paths; not a release manifest."""
import json
import hashlib
import shutil
import sqlite3
import sys
from pathlib import Path

from substancenet_master_catalog import atomic_json, stat_identity


def stage(work):
    root = work / 'lehd-portable'
    parts = root / 'parts'
    parts.mkdir(parents=True, exist_ok=True)
    entries = []
    if (root / "inventory.json").exists():
        raise ValueError("Staging already finalized")
    with sqlite3.connect(work / 'lehd-wide-verification.sqlite3') as verified, sqlite3.connect(work / 'lehd-wide-offsets.sqlite3') as offsets:
        for table, raw in offsets.execute('SELECT table_id,binding FROM offsets ORDER BY table_id'):
            b = json.loads(raw)
            asset = b['asset_id']
            assert asset.startswith('row-56-asset-') and asset.isascii() and asset.replace('-', '').isalnum()
            receipt = json.loads(verified.execute('SELECT receipt FROM parts WHERE id=?', (asset,)).fetchone()[0])
            src = Path(receipt['materialization'])
            dst = parts / (asset + '.parquet')
            if receipt['verification']['sha256'] != b['sha256']:
                raise ValueError(f'Conflicting verification for {asset}')
            if dst.is_symlink():
                raise ValueError(f'Unexpected link for {asset}')
            if not dst.exists():
                tmp = dst.with_suffix('.partial')
                before = stat_identity(src)
                shutil.copyfile(src, tmp)
                if stat_identity(src) != before:
                    raise ValueError(f'Input changed during copy: {asset}')
            else:
                tmp = dst
            with tmp.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if digest != b['sha256'] or tmp.stat().st_size != b['size_bytes']:
                raise ValueError(f'Staging digest mismatch for {asset}')
            if tmp != dst:
                tmp.rename(dst)
            entries.append(dict(path=dst.relative_to(root).as_posix(), table_id=table, asset_id=asset,
                                sha256=b['sha256'], size_bytes=b['size_bytes'], records=b['records']))
    if not entries:
        raise ValueError('No verified parts')
    atomic_json(root / 'inventory.json', {'state': 'staged', 'files': entries})
    summary = dict(parts=len(entries), records=sum(e['records'] for e in entries),
                   bytes=sum(e['size_bytes'] for e in entries))
    progress = json.loads((work / 'progress.json').read_text())
    progress['lehd_portable_staging'] = summary
    atomic_json(work / 'progress.json', progress)
    print(summary)


if __name__ == '__main__':
    stage(Path(sys.argv[1]))
