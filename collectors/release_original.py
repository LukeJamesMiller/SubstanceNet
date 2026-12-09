"""Verify an original hosted on a public SubstanceNet GitHub Release locally."""
import hashlib
from pathlib import Path

STAGING = (Path.home() / 'substancenet-release-staging').resolve()
PUBLIC_ROOT = 'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/'
EXTERNAL_KEYS = ('release_asset_id', 'asset_url', 'file_bytes', 'sha256', 'source_address')


def verify_release_original(sidecar, manifest):
    """Require matching provenance, byte count and SHA-256 in the processing copy."""
    name = sidecar['file_name']
    assert Path(name).name == name and sidecar['asset_url'].startswith(PUBLIC_ROOT)
    assert sidecar['asset_url'].endswith('/' + name) and sidecar['release_asset_id'] > 0
    assert manifest['external_originals'][name] == {key: sidecar[key] for key in EXTERNAL_KEYS}
    original = (STAGING / sidecar['staging_path']).resolve()
    assert original.is_relative_to(STAGING) and original.name == name and original.stat().st_size == sidecar['file_bytes']
    with original.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == sidecar['sha256']
