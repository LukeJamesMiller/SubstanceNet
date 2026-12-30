"""Quarantine the catalog HTML and redact only the identified telemetry credential."""

import hashlib
import json
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT / 'evidence' / 'catalog-product.body'
SANITIZED = ORIGINAL.with_name('catalog-product.sanitized.body')
REQUEST_LOG = ORIGINAL.with_suffix('.json')
MANIFEST = ROOT / 'redactions.json'
PRIVATE_PREFIX = '.substancenet-row49-quarantine-'
PATTERN = rb'"licenseKey":"([a-f0-9]{10})"'
REDACTION = b'[REDACTED]'


def describe(body):
    """Return byte length and SHA-256 without showing response bytes."""
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def main():
    """Preserve the original privately and emit a redaction manifest and public copy."""
    original = ORIGINAL.read_bytes()
    request = json.loads(REQUEST_LOG.read_text())
    original_details = describe(original)
    assert original_details == {key: request[key] for key in original_details}
    credentials = re.findall(PATTERN, original)
    assert len(credentials) == 2 and len(set(credentials)) == 1
    assert original.count(credentials[0]) == len(credentials)
    sanitized = original.replace(credentials[0], REDACTION)
    assert credentials[0] not in sanitized
    assert len(sanitized) == len(original)
    # A mode-0700 directory under the account home stays outside all worktrees.
    private_directory = Path(tempfile.mkdtemp(prefix=PRIVATE_PREFIX, dir=Path.home()))
    assert private_directory.stat().st_mode & 0o777 == 0o700
    private_file = private_directory / ORIGINAL.name
    private_file.touch(mode=0o600, exist_ok=False)
    private_file.write_bytes(original)
    assert describe(private_file.read_bytes()) == original_details
    SANITIZED.write_bytes(sanitized)
    sanitized_details = describe(sanitized)
    manifest = {
        'url': request['request'],
        'retrieved_utc': request['retrieved_utc'],
        'original_response': original_details,
        'public_copy': {'path': str(SANITIZED.relative_to(ROOT)), **sanitized_details},
        'redaction_method': 'Replaced two occurrences of an incidental New Relic browser telemetry license-key value with [REDACTED]. No content outside those two byte spans changed.',
        'redaction_count': len(credentials),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n')
    request['body'] = None
    request['sanitized_body'] = SANITIZED.name
    request['sanitized_bytes'] = sanitized_details['bytes']
    request['sanitized_sha256'] = sanitized_details['sha256']
    request['note'] = 'The original response body is in account-private quarantine; the public copy is sanitized. Top-level bytes and sha256 describe the original response.'
    REQUEST_LOG.write_text(json.dumps(request, indent=2) + '\n')
    ORIGINAL.unlink()
    print('Quarantined catalog response:', private_file)
    print('Redactions:', len(credentials))


if __name__ == '__main__':
    main()
