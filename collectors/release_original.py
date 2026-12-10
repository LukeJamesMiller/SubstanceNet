"""Verify an original hosted on a public SubstanceNet GitHub Release locally."""
import hashlib
import json
from pathlib import Path

STAGING = (Path.home() / 'substancenet-release-staging').resolve()
PUBLIC_ROOT = 'https://github.com/LukeJamesMiller/SubstanceNet/releases/download/'
REMOTE_CHECK = 'public-release-verification.json'
EXTERNAL_KEYS = ('release_asset_id', 'asset_url', 'file_bytes', 'sha256', 'source_address')
ASSET_NAME_FIELD = 'release_asset_name'
# GitHub replaces the spaces in these three exact publisher names with periods.
# Do not generalize this rule to other names or reverse-map arbitrary periods.
IQIES_SPACE_NAMES = {
    'first-2025-12-pos-iqies-2024-04-01': 'iQIES HHA_HOSPICE_ASC_data Q2 2024.csv',
    'first-2025-12-pos-iqies-2024-07-01': 'iQIES HHA_HOSPICE_ASC_data Q3 2024.csv',
    'first-2025-12-pos-iqies-2024-10-01': 'iQIES HHA_HOSPICE_ASC_data Q4 2024.csv',
}


def expected_release_asset_name(tag, original_name):
    """Bind each spelling pair to its one release tag; all other assets stay exact."""
    if tag in IQIES_SPACE_NAMES:
        assert original_name == IQIES_SPACE_NAMES[tag], 'Unexpected publisher filename for iQIES tag'
        return original_name.replace(' ', '.')
    assert original_name not in IQIES_SPACE_NAMES.values(), 'Unexpected release tag for iQIES original'
    return original_name


def release_external_entry(sidecar):
    """Keep existing manifest entries unchanged when the remote name is identical."""
    entry = {key: sidecar[key] for key in EXTERNAL_KEYS}
    if ASSET_NAME_FIELD in sidecar:
        entry[ASSET_NAME_FIELD] = sidecar[ASSET_NAME_FIELD]
    return entry


def verify_release_original(sidecar, manifest, directory=None):
    """Verify staged bytes or an indexed signed-out receipt; require the receipt for mapped names."""
    name = sidecar['file_name']
    url = sidecar['asset_url']
    assert Path(name).name == name and url.startswith(PUBLIC_ROOT)
    tag, separator, remote_path = url.removeprefix(PUBLIC_ROOT).partition('/')
    assert tag and separator and sidecar['release_asset_id'] > 0
    asset_name = expected_release_asset_name(tag, name)
    mapped = asset_name != name
    if mapped:
        assert sidecar[ASSET_NAME_FIELD] == asset_name
    else:
        assert ASSET_NAME_FIELD not in sidecar
    assert remote_path == asset_name
    assert manifest['external_originals'][name] == release_external_entry(sidecar)
    original = (STAGING / sidecar['staging_path']).resolve()
    assert original.is_relative_to(STAGING) and original.name == name
    if mapped or not original.exists():
        assert directory is not None and REMOTE_CHECK in manifest['files']
        receipt = (directory / REMOTE_CHECK).read_bytes()
        assert hashlib.sha256(receipt).hexdigest() == manifest['files'][REMOTE_CHECK]
        asset = json.loads(receipt)['assets'][name]
        assert asset == dict(name=asset_name, size=sidecar['file_bytes'], digest='sha256:'+sidecar['sha256'],
                             id=sidecar['release_asset_id'], browser_download_url=url, state='uploaded')
    if original.exists():
        assert original.stat().st_size == sidecar['file_bytes']
        with original.open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == sidecar['sha256']
