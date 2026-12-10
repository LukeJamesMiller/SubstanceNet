"""Verify an original hosted on a public SubstanceNet GitHub Release locally."""
import hashlib
import json
from pathlib import Path

STAGING = (Path.home() / 'substancenet-release-staging').resolve()
PUBLIC_ROOT = 'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/'
REMOTE_CHECK = 'public-release-verification.json'
EXTERNAL_KEYS = ('release_asset_id', 'asset_url', 'file_bytes', 'sha256', 'source_address')


def verify_release_original(sidecar, manifest, directory=None):
    """Verify staged bytes if present, or the indexed signed-out Release receipt after reclamation."""
    name = sidecar['file_name']
    assert Path(name).name == name and sidecar['asset_url'].startswith(PUBLIC_ROOT)
    assert sidecar['asset_url'].endswith('/' + name) and sidecar['release_asset_id'] > 0
    assert manifest['external_originals'][name] == {key: sidecar[key] for key in EXTERNAL_KEYS}
    original = (STAGING / sidecar['staging_path']).resolve()
    assert original.is_relative_to(STAGING) and original.name == name
    if not original.exists():
        assert directory is not None and REMOTE_CHECK in manifest['files']
        receipt = (directory / REMOTE_CHECK).read_bytes()
        assert hashlib.sha256(receipt).hexdigest() == manifest['files'][REMOTE_CHECK]
        asset = json.loads(receipt)['assets'][name]
        assert asset == dict(name=name, size=sidecar['file_bytes'], digest='sha256:'+sidecar['sha256'],
                             id=sidecar['release_asset_id'], browser_download_url=sidecar['asset_url'], state='uploaded')
        return
    assert original.stat().st_size == sidecar['file_bytes']
    with original.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == sidecar['sha256']
