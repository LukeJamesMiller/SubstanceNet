"""Verify a changed source and update only its entries in the existing snapshot manifest."""
from drive_original import verify_drive_original
from release_original import verify_release_original
from packed_handoff import verify_member
from split_original import verify_parts

import argparse
import hashlib
import json
import re
from pathlib import Path

from census_gazetteer import SNAPSHOTS, save_json

MANIFEST = 'manifest.json'


def index(label, row):
    """Validate the actual file set, then register its checked hashes in the snapshot index."""
    assert re.fullmatch(r'row_[0-9]{2}',row)
    root = SNAPSHOTS / label
    destination = root / row
    source = json.loads((destination / MANIFEST).read_text())
    snapshot = json.loads((root / MANIFEST).read_text())
    assert snapshot['snapshot'] == source['snapshot'] == label and snapshot['end_month'] == source['end_month']
    paths = sorted(path for path in destination.rglob('*') if path.is_file())
    assert {str(path.relative_to(destination)) for path in paths} == set(source['files']) | {MANIFEST}
    updates = {}
    for path in paths:
        name = str(path.relative_to(destination))
        with path.open('rb') as stream:
            checksum = hashlib.file_digest(stream,'sha256').hexdigest()
        if name != MANIFEST:
            assert checksum == source['files'][name], name
        if name.endswith('.sidecar.json'):
            receipt = json.loads(path.read_text())
            assert all(value not in ('',None,[],{}) for value in receipt.values())
            original = receipt['file_name']
            if 'drive_file_id' in receipt:
                verify_drive_original(receipt, source)
            elif 'release_asset_id' in receipt:
                verify_release_original(receipt, source, destination)
            elif 'packed_original' in receipt:
                verify_member(receipt, source)
            elif 'ordered_parts' in receipt:
                verify_parts(destination, receipt, source)
            else:
                assert name == original+'.sidecar.json' and receipt['sha256'] == source['files'][original]
                assert receipt['file_bytes'] == (destination / original).stat().st_size
        updates[str(path.relative_to(root))] = checksum
    assert not {name for name in snapshot['files'] if name.startswith(row+'/')} - set(updates)
    snapshot['files'].update(updates)
    save_json(root / MANIFEST,snapshot)
    print(f'{label}: verified {len(updates)} files for {row}. Other rows not rechecked.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('row')
    arguments = parser.parse_args()
    index(arguments.snapshot,arguments.row)
