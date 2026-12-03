"""Minimal sanitization of incidental application credentials in documentation."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATTERNS = {
    'embedded-api-key': re.compile(rb'(?<=API_KEY=)[A-Za-z0-9_-]{30,}(?=")'),
    'mapbox': re.compile(rb'(?:pk|sk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'),
}
MANIFEST = ROOT / 'redactions.json'
LOG = ROOT / 'requests.jsonl'
QUARANTINE = Path.home() / '.substancenet-private' / 'quarantine-row46-20261203T022819Z-35c5d659'


def sanitize(label):
    """Preserve the response privately and document the exact public replacement."""
    original = ROOT / f'{label}.body'
    body = original.read_bytes()
    candidate = body
    secrets = set()
    for pattern in PATTERNS.values():
        secrets.update(pattern.findall(body))
    if not secrets:
        return
    QUARANTINE.parent.mkdir(mode=0o700, exist_ok=True)
    QUARANTINE.mkdir(mode=0o700, exist_ok=True)
    assert QUARANTINE.stat().st_mode & 0o077 == 0
    backup = QUARANTINE / original.name
    with backup.open('xb') as stream:
        backup.chmod(0o600)
        stream.write(body)
    assert backup.read_bytes() == body
    for secret in sorted(secrets, key=len, reverse=True):
        candidate = candidate.replace(secret, b'[REDACTED INCIDENTAL CREDENTIAL]')
    public = ROOT / f'{label}.sanitized.js'
    public.write_bytes(candidate)
    entries = [json.loads(line) for line in LOG.read_text().splitlines()]
    record = next(entry for entry in entries if entry['label'] == label)
    assert record['sha256'] == hashlib.sha256(body).hexdigest()
    item = dict(label=label, url=record['url'], time_utc=record['time_utc'],
                original_bytes=len(body), original_sha256=record['sha256'],
                public_path=public.name, public_bytes=len(candidate),
                public_sha256=hashlib.sha256(candidate).hexdigest(),
                redactions=sum(body.count(secret) for secret in secrets),
                method='Exact replacement of incidental client credential strings only; original retained in account-only local quarantine.')
    previous = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []
    MANIFEST.write_text(json.dumps(previous + [item], indent=2) + '\n')
    record.update(path=public.name, sanitized=True)
    LOG.write_text(''.join(json.dumps(entry) + '\n' for entry in entries))
    original.unlink()
    print(label, 'redactions:', item['redactions'])


if __name__ == '__main__':
    import sys
    sanitize(sys.argv[1])
