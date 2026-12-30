"""Reclaim registered QCEW partition copies from a finished private job."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
PRODUCTION = Path('/mnt/substancenet_data/production-jobs')
SOURCE = Path('snapshots/first-2025-12/row_35')
PUBLISHED = 'origin/main'
RECEIPT = 'partition-hashes.json'
PREFIX = re.compile(r'\d{4}-part-\d{5}')
CHECK_SUFFIX = '-checks.json'
LONG_SUFFIXES = (CHECK_SUFFIX, '-values.csv.gz', '-context.csv.gz')
WIDE_SUFFIXES = (CHECK_SUFFIX, '-wide.parquet')


def git(*arguments):
    """Read local Git evidence without altering files or refs."""
    return subprocess.check_output(['git', *arguments], cwd=REPOSITORY)


def reclaim(batch, apply):
    """Check the full list against published Git objects before removing any duplicate."""
    if not __debug__:
        raise RuntimeError('Integrity checks require Python without optimization')
    assert batch == batch.resolve(strict=True) and batch.is_relative_to(PRODUCTION)
    assert batch.name == 'batch'
    revision = git('rev-parse', PUBLISHED).decode().strip()
    manifest = json.loads(git('show', f'{revision}:{SOURCE}/manifest.json'))['files']
    eligible = []
    logical = allocated = 0
    for receipt in sorted(batch.glob(f'partition-*/{RECEIPT}')):
        assert receipt == receipt.resolve(strict=True)
        hashes = json.loads(receipt.read_bytes())
        check_name, = [name for name in hashes if name.endswith(CHECK_SUFFIX)]
        prefix = check_name.removesuffix(CHECK_SUFFIX)
        assert PREFIX.fullmatch(prefix)
        valid_rosters = [{prefix + suffix for suffix in suffixes}
                         for suffixes in (LONG_SUFFIXES, WIDE_SUFFIXES)]
        assert set(hashes) in valid_rosters
        for name, checksum in hashes.items():
            assert manifest[name] == checksum
            private = receipt.parent / name
            assert private == private.resolve(strict=True) and private.is_file()
            reference = f'{revision}:{SOURCE / name}'
            size = private.stat().st_size
            assert int(git('cat-file', '-s', reference)) == size
            assert git('hash-object', '--no-filters', str(private)) == git('rev-parse', reference)
            with private.open('rb') as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == checksum
            assert private.stat().st_nlink == 1
            eligible.append(private)
            logical += size
            allocated += private.stat().st_blocks * 512
    assert eligible and len(set(eligible)) == len(eligible)
    if apply:
        for private in eligible:
            private.unlink()
    print(revision, len(eligible), logical, allocated, 'removed' if apply else 'eligible')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path, help='batch directory of a confirmed finished job')
    parser.add_argument('--apply', action='store_true')
    arguments = parser.parse_args()
    reclaim(arguments.batch, arguments.apply)
