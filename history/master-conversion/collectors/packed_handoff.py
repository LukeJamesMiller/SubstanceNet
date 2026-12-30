"""Verify originals stored once, inside owner-supplied repository ZIPs."""
from pathlib import Path
from zipfile import ZipFile
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[1]


def verify_member(sidecar, manifest):
    """Check both references against the bytes of the named original."""
    source = sidecar['packed_original']
    assert source == manifest['packed_originals'][sidecar['file_name']]
    with ZipFile(ROOT / source['archive']) as archive:
        assert archive.namelist().count(source['member']) == 1
        body = archive.read(source['member'])
    assert len(body) == sidecar['file_bytes']
    assert sha256(body).hexdigest() == sidecar['sha256'] == source['sha256']
