"""Sanitize public Box application pages before handing evidence to the coordinator."""
import hashlib
import json
from pathlib import Path
import re

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
BOX_RECEIPTS = ('app-bdc-public-data-api-spec', 'app-bdc-data-downloads-output',
                'app-bdc-public-data-api-swagger')
SENSITIVE_FIELD = re.compile(
    rb'"(requestToken|[A-Za-z]+APIKey|sharedName)":"([A-Za-z0-9_-]{20,})"', re.I
)
MARKER = b'[REDACTED INCIDENTAL WEBSITE CREDENTIAL]'
MANIFEST = EVIDENCE / 'box-redactions.json'
QUARANTINE = Path.home() / '.substancenet-private-quarantine' / EVIDENCE.parent.name


def sanitize():
    """Replace exact sensitive strings, retaining counts and both sets of checksums."""
    assert not MANIFEST.exists()
    documents = {}
    all_credentials = set()
    for name in BOX_RECEIPTS:
        receipt_path = EVIDENCE / f'{name}.json'
        receipt = json.loads(receipt_path.read_bytes())
        raw_path = EVIDENCE / receipt['body']
        content = raw_path.read_bytes()
        assert receipt['sha256'] == hashlib.sha256(content).hexdigest()
        assert len(content) == receipt['bytes']
        fields = {}
        for field, value in SENSITIVE_FIELD.findall(content):
            fields[field.decode()] = value
        assert len(fields) == 5, sorted(fields)
        all_credentials.update(fields.values())
        documents[name] = (receipt_path, receipt, raw_path, content, fields)
    for name, document in documents.items():
        receipt_path, receipt, raw_path, content, fields = document
        counts = {}
        for field, value in fields.items():
            counts[field] = content.count(value)
        sanitized = content
        for value in sorted(all_credentials, key=len, reverse=True):
            sanitized = sanitized.replace(value, MARKER)
        assert all(value not in sanitized for value in all_credentials)
        assert content.count(MARKER) == 0 and sanitized.count(MARKER) == sum(counts.values())
        safe_path = EVIDENCE / f'{name}.sanitized.html'
        safe_path.write_bytes(sanitized)
        # Never remove the original before independently verifying a private copy.
        QUARANTINE.mkdir(mode=0o700, parents=True, exist_ok=True)
        assert QUARANTINE.stat().st_mode & 0o077 == 0
        original = QUARANTINE / receipt['sha256']
        with original.open('xb') as output:
            output.write(content)
        original.chmod(0o600)
        assert original.read_bytes() == content
        raw_path.unlink()
        receipt['sanitized'] = {
            'path': safe_path.name, 'sha256': hashlib.sha256(sanitized).hexdigest(),
            'bytes': len(sanitized), 'counts_by_field': counts,
            'method': 'Exact-string replacement of detected values in all occurrences',
        }
        receipt.update(body=None, note='Original website response verified in private quarantine. '
                       'The outer size and hash identify the original, not the sanitized copy.')
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    # Verify that no known value can escape through another worker artifact.
    for path in EVIDENCE.iterdir():
        if path.is_file():
            content = path.read_bytes()
            assert all(value not in content for value in all_credentials), path
    MANIFEST.write_text(json.dumps(list(BOX_RECEIPTS), indent=2) + '\n')


if __name__ == '__main__':
    sanitize()
