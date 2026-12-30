"""Secure original HUD and Census documentation before making public evidence copies."""

import json
import os
import re
from pathlib import Path

from probe import EVIDENCE, QUARANTINE, digest

MARKER = b'[REDACTED WEBSITE CREDENTIAL]'
VALUE_PATTERNS = (
    re.compile(rb'name="(?:authenticity_token|csrf_token)"\s+value="([^"\s]+)"'),
    re.compile(rb'data-cf-beacon=[^>]*?"token":"([a-zA-Z0-9]+)"'),
)


def secure_and_redact():
    """Check every original hash and remove only observed token values from public copies."""
    QUARANTINE.mkdir(mode=0o700, exist_ok=True)
    assert QUARANTINE.stat().st_mode & 0o077 == 0
    for receipt_path in sorted(EVIDENCE.glob('*.json')):
        try:
            receipt = json.loads(receipt_path.read_bytes())
        except ValueError:
            continue  # Some HTTP error bodies have a JSON extension.
        if not isinstance(receipt, dict) or 'original_sha256' not in receipt:
            continue
        original_path = receipt_path.with_suffix('')
        private_path = QUARANTINE / original_path.name
        original = (private_path if private_path.exists() else original_path).read_bytes()
        assert digest(original) == receipt['original_sha256']
        assert len(original) == receipt['original_bytes'] <= 10_000_000
        values = set()
        for pattern in VALUE_PATTERNS:
            values.update(pattern.findall(original))
        if not values:
            assert digest(original) == receipt['sha256']
            continue
        if not private_path.exists():
            with os.fdopen(os.open(private_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as handle:
                handle.write(original)
        assert private_path.read_bytes() == original and private_path.stat().st_mode & 0o077 == 0
        sanitized = original
        count = 0
        for value in sorted(values, key=len, reverse=True):
            count += sanitized.count(value)
            sanitized = sanitized.replace(value, MARKER)
        public_path = original_path.with_name(original_path.name + '.sanitized')
        public_path.write_bytes(sanitized)
        receipt.update(saved=public_path.name, bytes=len(sanitized), sha256=digest(sanitized),
                       redactions=count, redaction_method='Replaced only form token and beacon token values after capture; originals in private quarantine.')
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
        original_path.unlink(missing_ok=True)
        print(public_path.name, count)


if __name__ == '__main__':
    secure_and_redact()
