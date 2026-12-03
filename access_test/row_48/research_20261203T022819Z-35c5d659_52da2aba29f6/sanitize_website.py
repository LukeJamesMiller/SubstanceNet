"""Remove incidental Esri and Mapbox infrastructure keys from a website evidence copy."""
import hashlib
import json
import os
from pathlib import Path
import re
import sys

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
PRIVATE_ROOT = Path.home() / '.substancenet-private-quarantine'
PRIVATE_DIRECTORY = PRIVATE_ROOT / Path(__file__).resolve().parent.name
ESRI_PATTERN = re.compile(rb'(?<![A-Za-z0-9_-])(?:AAPT|AAPK)[A-Za-z0-9_-]{45,}(?![A-Za-z0-9_-])')
WEBSITE_PATTERN = re.compile(ESRI_PATTERN.pattern + rb'|(?:pk|sk|tk)\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}')
REDACTION = b'[REDACTED WEBSITE CREDENTIAL]'


def digest(body):
    """Return a SHA-256 hex digest."""
    return hashlib.sha256(body).hexdigest()


def sanitize(label):
    """Keep the original bytes in private quarantine and preserve both hashes."""
    manifest = EVIDENCE / f'{label}.request.json'
    entry = json.loads(manifest.read_text())
    original_path = EVIDENCE / entry['body']
    original = original_path.read_bytes()
    assert digest(original) == entry['sha256']
    sanitized, redaction_count = WEBSITE_PATTERN.subn(REDACTION, original)
    assert redaction_count > 0
    assert not WEBSITE_PATTERN.search(sanitized)
    PRIVATE_ROOT.mkdir(mode=0o700, exist_ok=True)
    PRIVATE_DIRECTORY.mkdir(mode=0o700, exist_ok=True)
    for directory in (PRIVATE_ROOT, PRIVATE_DIRECTORY):
        assert directory.stat().st_uid == os.getuid()
        assert not directory.stat().st_mode & 0o077
        assert not directory.is_symlink()
    private_path = PRIVATE_DIRECTORY / original_path.name
    with open(private_path, 'xb', opener=lambda path, flags: os.open(path, flags, 0o600)) as handle:
        handle.write(original)
    assert private_path.read_bytes() == original
    original_path.unlink()
    sanitized_name = f'{label}.sanitized.js'
    (EVIDENCE / sanitized_name).write_bytes(sanitized)
    entry.update(original_sha256=entry['sha256'], original_bytes=entry['bytes'], body=sanitized_name,
                 bytes=len(sanitized), sha256=digest(sanitized), credential_pattern_matches=0,
                 redactions=redaction_count, redaction_method='Only incidental Esri and Mapbox credential values were replaced with [REDACTED WEBSITE CREDENTIAL]. Unchanged originals are account-only in private quarantine.')
    manifest.write_text(json.dumps(entry, indent=2) + '\n')
    print(label, 'redactions:', redaction_count)


if __name__ == '__main__':
    assert len(sys.argv) == 2
    sanitize(sys.argv[1])
