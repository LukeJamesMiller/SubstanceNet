"""Verify and optionally restore a split original outside a snapshot directory."""
import argparse
import hashlib
import json
from pathlib import Path

PART_BYTES = 64 * 1024 * 1024
GIT_LIMIT = 100_000_000


def verify_parts(directory, receipt, manifest, output=None):
    """Reassemble in recorded order and check both the individual and whole hashes."""
    checksum = hashlib.sha256()
    size = 0
    for number, part in enumerate(receipt['ordered_parts'], 1):
        name = part['file_name']
        assert name == f"{receipt['file_name']}.part{number:03}"
        body = (directory/name).read_bytes()
        assert hashlib.sha256(body).hexdigest() == part['sha256'] == manifest['files'][name]
        assert len(body) == part['file_bytes']
        checksum.update(body)
        size += len(body)
        if output is not None:
            output.write(body)
    assert checksum.hexdigest() == receipt['sha256'] == manifest['split_originals'][receipt['file_name']]
    assert size == receipt['file_bytes']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sidecar', type=Path)
    parser.add_argument('destination', type=Path)
    arguments = parser.parse_args()
    directory = arguments.sidecar.parent
    assert not arguments.destination.resolve().is_relative_to(directory.resolve())
    with arguments.destination.open('xb') as output:
        verify_parts(directory, json.loads(arguments.sidecar.read_text()),
                     json.loads((directory/'manifest.json').read_text()), output)
