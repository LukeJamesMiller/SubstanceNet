"""Index every file in a snapshot, checking source inventories before writing."""

from drive_original import verify_drive_original
from release_original import verify_release_original
from packed_handoff import verify_member
from split_original import verify_parts

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'snapshots'
MANIFEST = 'manifest.json'


def index_snapshot(label):
    """Check source hashes and sidecars; list every payload and source manifest."""
    directory = ROOT / label
    files = {}
    for entry in sorted(directory.iterdir()):
        if entry.name == MANIFEST:
            continue
        source_manifest = entry / MANIFEST
        metadata = json.loads(source_manifest.read_text())
        expected = metadata['files']
        assert metadata['snapshot'] == label
        actual = {str(path.relative_to(entry)) for path in entry.rglob('*') if path.is_file()}
        assert actual == set(expected) | {MANIFEST}
        for name in sorted(actual):
            path = entry / name
            with path.open('rb') as stream:
                checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
            if name != MANIFEST:
                assert checksum == expected[name], f'Integrity failure: {path}'
            if name.endswith('.sidecar.json'):
                sidecar = json.loads(path.read_text())
                assert all(value not in (None, '', [], {}) for value in sidecar.values())
                if 'drive_file_id' in sidecar:
                    verify_drive_original(sidecar, metadata)
                elif 'release_asset_id' in sidecar:
                    verify_release_original(sidecar, metadata, entry)
                elif 'packed_original' in sidecar:
                    verify_member(sidecar, metadata)
                elif 'ordered_parts' in sidecar:
                    verify_parts(entry, sidecar, metadata)
                else:
                    assert sidecar['sha256'] == expected[sidecar['file_name']]
                    assert sidecar['file_bytes'] == (entry / sidecar['file_name']).stat().st_size
            files[str(path.relative_to(directory))] = checksum
    assert files
    content = {'snapshot': label, 'end_month': metadata['end_month'], 'snapshot_date': metadata['snapshot_date'], 'files': files}
    destination = directory / MANIFEST
    destination.write_text(json.dumps(content, indent=2) + '\n')
    print(f'{label}: verified {len(files)} files')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    index_snapshot(parser.parse_args().snapshot)
