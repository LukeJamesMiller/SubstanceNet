"""Preserve original index HTML privately and redact the embedded FacetWP nonce."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
RECEIPTS = ROOT / 'requests.jsonl'
QUARANTINE = Path.home() / '.substancenet-row-25-quarantine'
INDEX_LABELS = {'usc-optic-research', 'usc-optic-research-page-2'}
FACET_NONCE = re.compile(rb'("nonce"\s*:\s*")[a-fA-F0-9]{10}(?=")')
REDACTION = rb'\1[incidental FacetWP nonce redacted]'


def sanitize_receipts():
    """Verify each original, preserve it with private permissions and update its receipt."""
    receipts = [json.loads(line) for line in RECEIPTS.read_text().splitlines()]
    QUARANTINE.mkdir(mode=0o700, exist_ok=True)
    QUARANTINE.chmod(0o700)
    for receipt in receipts:
        if receipt['label'] not in INDEX_LABELS or 'original_sha256' in receipt:
            continue
        original = ROOT / receipt['body']
        body = original.read_bytes()
        digest = hashlib.sha256(body).hexdigest()
        assert digest == receipt['sha256'] and len(body) == receipt['bytes']
        sanitized, count = FACET_NONCE.subn(REDACTION, body)
        assert count == 1, 'Expected exactly one incidental FacetWP nonce per index page'
        private_copy = QUARANTINE / digest
        if private_copy.exists():
            assert private_copy.read_bytes() == body, 'Mismatched private backup'
        else:
            private_copy.touch(mode=0o600, exist_ok=False)
            private_copy.write_bytes(body)
        assert (private_copy.stat().st_mode & 0o077) == 0, 'Unsafe private backup mode'
        public_copy = ROOT / (receipt['label'] + '.sanitized.body')
        with public_copy.open('xb') as stream:
            stream.write(sanitized)
        original.unlink()
        receipt['original_bytes'] = receipt['bytes']
        receipt['original_sha256'] = digest
        receipt['redaction_count'] = count
        receipt['redaction_method'] = 'Replace only the embedded FacetWP JSON nonce value with a labeled marker.'
        receipt['body'] = public_copy.name
        receipt['bytes'] = len(sanitized)
        receipt['sha256'] = hashlib.sha256(sanitized).hexdigest()
    RECEIPTS.write_text(''.join(json.dumps(receipt) + '\n' for receipt in receipts))


if __name__ == '__main__':
    sanitize_receipts()
