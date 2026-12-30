"""Verify ordered Release parts, optionally restoring the original to a new path."""
import argparse
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path

BLOCK = 4*1024*1024


def restore(receipt, directory, destination):
    """Check member sizes, names and SHA-256 as well as total size and whole-file hash."""
    original = receipt['file_name']
    assert Path(original).name == original and receipt['ordered_parts']
    total = 0
    whole = hashlib.sha256()
    with (destination.open('xb') if destination else nullcontext()) as output:
        for number, part in enumerate(receipt['ordered_parts'],1):
            assert part['file_name'] == f'{original}.part{number:03}'
            path = directory/part['file_name']
            assert path.stat().st_size == part['file_bytes']
            checksum = hashlib.sha256()
            with path.open('rb') as stream:
                while block := stream.read(BLOCK):
                    checksum.update(block)
                    whole.update(block)
                    total += len(block)
                    if output:
                        output.write(block)
            assert checksum.hexdigest() == part['sha256']
        assert total == receipt['file_bytes'] and whole.hexdigest() == receipt['sha256']
    print('Verified',original,total,'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt',type=Path)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--destination',type=Path)
    arguments = parser.parse_args()
    restore(json.loads(arguments.receipt.read_bytes()),arguments.directory,arguments.destination)
