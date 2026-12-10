"""Remove duplicate Parquet parts only from explicitly selected finished private LEHD batches."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

REPOSITORY = Path(__file__).resolve().parents[1]
PRODUCTION = Path('/mnt/substancenet_data/production-jobs')
ROW = 'snapshots/first-2025-12/row_56'
PUBLISHED = 'origin/main'
TABLE = re.compile(r'[a-z]{2}_od_(?:aux|main)_JT0[0-5]_\d{4}')
CHUNK = 1024 * 1024


def git(*arguments):
    """Inspect the fetched public branch without changing it."""
    return subprocess.check_output(['git', *arguments], cwd=REPOSITORY)


def verify_part(path, size, checksum, object_id):
    """Verify both the manifest digest and Git blob identity in one read."""
    assert path == path.resolve(strict=True) and path.is_file()
    metadata = path.stat()
    assert metadata.st_nlink == 1 and metadata.st_size == size
    content = hashlib.sha256()
    blob = hashlib.sha1(f'blob {size}\0'.encode())
    with path.open('rb') as stream:
        while block := stream.read(CHUNK):
            content.update(block)
            blob.update(block)
    assert content.hexdigest() == checksum and blob.hexdigest() == object_id
    return metadata


def reclaim(batches, apply):
    """Validate every part before unlinking any. Retain originals and check receipts."""
    if not __debug__:
        raise RuntimeError('Integrity checks require Python without optimization')
    revision = git('rev-parse', PUBLISHED).decode().strip()
    manifest = json.loads(git('show', f'{revision}:{ROW}/manifest.json'))['files']
    tree = {}
    for line in git('ls-tree', '-r', revision, ROW + '/wide').decode().splitlines():
        header, name = line.split('\t')
        tree[name] = header.split()[2]
    eligible = {}
    receipts = []
    for batch in batches:
        assert batch == batch.resolve(strict=True) and batch.is_relative_to(PRODUCTION) and batch.name == 'batch'
        for receipt in sorted(batch.glob('*/checks.json')):
            prefix = receipt.parent.name
            assert TABLE.fullmatch(prefix) and receipt == receipt.resolve(strict=True)
            relative = 'wide/' + prefix + '/'
            raw = receipt.read_bytes()
            assert hashlib.sha256(raw).hexdigest() == manifest[relative + receipt.name]
            receipts.append(receipt)
            for ordinal, part in enumerate(json.loads(raw)['parts']):
                name = part['file']
                assert name == f'part-{ordinal:04d}.parquet'
                assert manifest[relative + name] == part['sha256']
                path = receipt.parent / name
                assert path not in eligible
                eligible[path] = verify_part(path, part['bytes'], part['sha256'], tree[ROW + '/' + relative + name])
    assert eligible
    if apply:
        for path, metadata in eligible.items():
            observed = path.lstat()
            assert (observed.st_ino, observed.st_size, observed.st_ctime_ns) == (metadata.st_ino, metadata.st_size, metadata.st_ctime_ns)
            path.unlink()
    print(json.dumps(dict(published_revision=revision, batch_ids=[batch.parent.name for batch in batches],
                          parts=len(eligible), receipts_retained=len(receipts), applied=apply,
                          logical_bytes=sum(stat.st_size for stat in eligible.values()),
                          allocated_bytes=sum(stat.st_blocks * 512 for stat in eligible.values())), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batches', nargs='+', type=Path)
    parser.add_argument('--apply', action='store_true')
    arguments = parser.parse_args()
    reclaim(arguments.batches, arguments.apply)
