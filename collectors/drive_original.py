"""Check an externally stored original against both manifests using its private local copy."""
import hashlib
import re
from pathlib import Path

from drive_handoff_transfer import PRIVATE


def verify_drive_original(sidecar, manifest):
    """Require the Drive ID, byte count, and SHA-256 to match the source inventory."""
    name = sidecar['file_name']
    identifier = sidecar['drive_file_id']
    assert Path(name).name == name and re.fullmatch(r'[A-Za-z0-9_-]+', identifier)
    record = manifest['external_originals'][name]
    assert record == {key: sidecar[key] for key in ('drive_file_id', 'file_bytes', 'sha256', 'source_address')}
    path = PRIVATE / identifier / name
    assert path.stat().st_size == sidecar['file_bytes']
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == sidecar['sha256']
