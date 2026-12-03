"""Quarantine website response originals and minimally redact ephemeral infrastructure values."""
import hashlib
import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.jsonl'
PRIVATE = Path.home() / '.substancenet-row-25-quarantine'
REDACTION = b'[incidental credential redacted]'
NBER_FIELDS = (
    rb'"csp":\{"nonce":"([^"\r\n]+)"',
    rb'name="form_build_id" value="([^"\r\n]+)"',
)
WILEY_FIELDS = (
    rb'nonce="([^"\r\n]+)"',
    rb'\b(?:cH|md|mdrd):\s*\x27([^\x27\r\n]+)\x27',
    rb'\b__cf_chl_(?:tk|f_tk|rt_tk)=([^\s\x27"<>;&]+)',
)


def retain_private(body):
    """Store the immutable response by hash in an account-only directory."""
    digest = hashlib.sha256(body).hexdigest()
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    PRIVATE.chmod(0o700)
    path = PRIVATE / digest
    if not path.exists():
        path.touch(mode=0o600, exist_ok=False)
        path.write_bytes(body)
    assert path.read_bytes() == body
    assert path.stat().st_mode & 0o777 == 0o600
    return digest


def sanitize_body(label, body, receipt):
    """Redact identified field values wherever they recur, before writing public evidence."""
    if label.startswith('nber-'):
        fields = NBER_FIELDS
    elif label == 'wiley-hec-4446':
        fields = WILEY_FIELDS
    else:
        return body
    values = set()
    for field in fields:
        for value in re.findall(field, body):
            assert value != REDACTION
            values.add(value)
            escaped = html.escape(value.decode('ascii')).encode('ascii')
            values.add(escaped)
    if not values:
        return body
    pattern = re.compile(b'|'.join(re.escape(value) for value in sorted(values, key=len, reverse=True)))
    sanitized, count = pattern.subn(REDACTION, body)
    assert count > 0 and not pattern.search(sanitized)
    receipt['original_sha256'] = retain_private(body)
    receipt['original_bytes'] = len(body)
    receipt['redaction_count'] = count
    receipt['redaction_method'] = 'Literal replacement of detected CSP nonce, form build ID, or challenge token values, including repeated copies.'
    return sanitized


def verify_or_update_existing():
    """Regenerate the Wiley evidence from its private original after adding challenge fields."""
    receipts = [json.loads(line) for line in LOG.read_text().splitlines()]
    for receipt in receipts:
        if receipt['label'] != 'wiley-hec-4446':
            continue
        body = (PRIVATE / receipt['original_sha256']).read_bytes()
        assert hashlib.sha256(body).hexdigest() == receipt['original_sha256']
        sanitized = sanitize_body(receipt['label'], body, receipt)
        (ROOT / receipt['body']).write_bytes(sanitized)
        receipt['bytes'] = len(sanitized)
        receipt['sha256'] = hashlib.sha256(sanitized).hexdigest()
    LOG.write_text(''.join(json.dumps(receipt) + '\n' for receipt in receipts))


if __name__ == '__main__':
    verify_or_update_existing()
