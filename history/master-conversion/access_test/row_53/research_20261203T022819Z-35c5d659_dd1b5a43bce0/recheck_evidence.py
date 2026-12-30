"""Reapply updated credential patterns to verified quarantined originals and check public evidence."""

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

sys.dont_write_bytecode = True
from probe import CAP, EVIDENCE, PATTERNS, QUARANTINE, REQUEST_CAP, count_credentials

FOLDER = Path(__file__).resolve().parent


def digest(content):
    """Return the SHA-256 of original or public bytes."""
    return hashlib.sha256(content).hexdigest()


def refresh_copy(name):
    """Keep an immutable private original and redact only matching credential material."""
    metadata_file = EVIDENCE / f'{name}.json'
    metadata = json.loads(metadata_file.read_text())
    public_file = EVIDENCE / metadata['body']
    original_file = QUARANTINE / f'{name}.body'
    if original_file.exists():
        original = original_file.read_bytes()
        assert digest(original) == metadata['original_sha256']
    else:
        original = public_file.read_bytes()
        assert digest(original) == metadata['sha256']
        for directory in (QUARANTINE.parent, QUARANTINE):
            directory.mkdir(mode=0o700, exist_ok=True)
            details = directory.lstat()
            assert stat.S_ISDIR(details.st_mode)
            assert details.st_uid == os.getuid() and details.st_mode & 0o077 == 0
        descriptor = os.open(original_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode=0o600)
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(original)
    sanitized = original
    redaction_count = 0
    for pattern in PATTERNS:
        sanitized, changed = re.subn(pattern, b'[REDACTED INCIDENTAL CREDENTIAL]', sanitized, flags=re.I)
        redaction_count += changed
    assert redaction_count and not count_credentials(sanitized)
    sanitized_file = EVIDENCE / f'{name}.sanitized.body'
    sanitized_file.write_bytes(sanitized)
    if sanitized_file != public_file:
        public_file.unlink()
    metadata.update(body=sanitized_file.name, bytes=len(sanitized), sha256=digest(sanitized),
                    original_bytes=len(original), original_sha256=digest(original),
                    redaction_count=redaction_count,
                    redaction_method='Matched credential text replaced with [REDACTED INCIDENTAL CREDENTIAL]')
    metadata_file.write_text(json.dumps(metadata, indent=2) + '\n')


def verify():
    """Verify retention, request cap, byte limits, hashes, and absence of exact detected values."""
    logs = list(EVIDENCE.glob('*.json'))
    assert len(logs) <= REQUEST_CAP
    detected = set()
    replies = 0
    for log in logs:
        metadata = json.loads(log.read_text())
        assert metadata['address'].startswith('https://') and metadata['retrieved_utc']
        if metadata['body'] is not None:
            body = (EVIDENCE / metadata['body']).read_bytes()
            assert len(body) == metadata['bytes'] <= CAP
            assert digest(body) == metadata['sha256']
            replies += 1
        if 'original_sha256' in metadata:
            original = (QUARANTINE / f'{log.stem}.body').read_bytes()
            assert len(original) == metadata['original_bytes']
            assert digest(original) == metadata['original_sha256']
            for pattern in PATTERNS:
                for match in re.finditer(pattern, original, re.I):
                    detected.add(match.group())
    files = [path for path in FOLDER.rglob('*') if path.is_file()]
    for path in files:
        content = path.read_bytes()
        assert not count_credentials(content), path.name
        assert not any(value in content for value in detected), path.name
    print(f'{len(logs)} logged replies; {replies} retained bodies verified; {len(files)} public files scanned.')


if __name__ == '__main__':
    for entry in sys.argv[1:]:
        refresh_copy(entry)
    verify()
