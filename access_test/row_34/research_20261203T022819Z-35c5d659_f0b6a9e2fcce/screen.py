"""Quarantine website credentials and verify publishable BLS probe evidence."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.json'
LIMIT = 10_000_000
REDACTION = b'[REDACTED INCIDENTAL WEBSITE CREDENTIAL]'
TOKEN = re.compile(rb'\b(?:sk|pk|tk)\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})|-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----')
ASSIGNED = re.compile(rb'''(?i)["']?(?:api[_-]?key|access[_-]?token|password|client[_-]?secret)["']?\s*[:=]\s*["']([A-Za-z0-9_+/.-]{24,})["']''')
BROWSER_LICENSE = re.compile(rb'''["']?licenseKey["']?\s*:\s*["']([a-f0-9]{10,})["']''', re.I)


def credential_values(body):
    """Identify candidate credentials without displaying the matched values."""
    return set(TOKEN.findall(body)) | set(ASSIGNED.findall(body)) | set(BROWSER_LICENSE.findall(body))


def sha256(body):
    """Return the SHA-256 digest for the given bytes."""
    return hashlib.sha256(body).hexdigest()


def redact(original, matches):
    """Replace all occurrences of each identified value and count replacements."""
    sanitized = original
    count = 0
    for match in sorted(matches, key=len, reverse=True):
        count += sanitized.count(match)
        sanitized = sanitized.replace(match, REDACTION)
    assert not credential_values(sanitized)
    return sanitized, count


def quarantine(entries):
    """Transfer original website responses with credentials to private storage."""
    for entry in entries:
        if 'path' not in entry or 'sanitized_path' in entry:
            continue
        public_path = ROOT / entry['path']
        original = public_path.read_bytes()
        assert sha256(original) == entry['sha256']
        matches = credential_values(original)
        if not matches:
            continue
        private_dir = Path(tempfile.mkdtemp(prefix='substancenet-row34-quarantine-', dir=Path.home()))
        assert private_dir.stat().st_mode & 0o077 == 0
        private_path = private_dir / (entry['name'] + '.original')
        private_path.touch(mode=0o600, exist_ok=False)
        private_path.write_bytes(original)
        sanitized, count = redact(original, matches)
        sanitized_path = public_path.with_suffix('.sanitized.body')
        with sanitized_path.open('xb') as handle:
            handle.write(sanitized)
        entry.update(quarantine=private_dir.name, redaction_count=count,
                     redaction_method='Replace every occurrence of detected incidental credential values only.',
                     sanitized_size=len(sanitized), sanitized_sha256=sha256(sanitized),
                     sanitized_path=str(sanitized_path.relative_to(ROOT)))
        del entry['path']
        public_path.unlink()
        print(entry['name'], count, 'redactions; original quarantined')
    LOG.write_text(json.dumps(entries, indent=2) + '\n')


def validate(entries):
    """Check request evidence, sizes, credential removal, and catalog metadata."""
    assert len(entries) == len({entry['url'] for entry in entries}) == 24
    evidence_paths = set()
    private_values = set()
    for entry in entries:
        assert entry['requested_at'].endswith('+00:00')
        assert urlsplit(entry['url']).scheme == 'https'
        if entry['method'] == 'HEAD':
            assert entry['status'] == 403 and entry['headers']['Content-Type'] == 'text/html'
            assert 'path' not in entry and 'sanitized_path' not in entry
            continue
        if 'sanitized_path' in entry:
            private_dir = Path.home() / entry['quarantine']
            private_path = private_dir / (entry['name'] + '.original')
            assert private_dir.stat().st_mode & 0o077 == 0
            assert private_path.stat().st_mode & 0o077 == 0
            original = private_path.read_bytes()
            matches = credential_values(original)
            assert matches
            private_values.update(matches)
            expected, count = redact(original, matches)
            assert count == entry['redaction_count']
            public_path = ROOT / entry['sanitized_path']
            sanitized = public_path.read_bytes()
            assert sanitized == expected
            assert len(sanitized) == entry['sanitized_size'] <= LIMIT
            assert sha256(sanitized) == entry['sanitized_sha256']
        else:
            public_path = ROOT / entry['path']
            original = public_path.read_bytes()
        assert len(original) == entry['size'] <= LIMIT
        assert sha256(original) == entry['sha256']
        evidence_paths.add(public_path)
    assert evidence_paths == set((ROOT / 'evidence').glob('*.body'))
    for artifact in ROOT.rglob('*'):
        if artifact.is_file():
            contents = artifact.read_bytes()
            assert not credential_values(contents), artifact
            assert not any(value in contents for value in private_values), artifact
    catalog = next(entry for entry in entries if entry['name'] == 'federal-catalog-product')
    metadata = (ROOT / catalog.get('sanitized_path', catalog.get('path'))).read_bytes()
    for fact in (b'DOL-BLS-3060-01', b'https://creativecommons.org/publicdomain/zero/1.0/',
                 b'counties, metropolitan areas, and many cities', b'www.bls.gov/lau/data.htm',
                 b'download.bls.gov/pub/time.series/la/la.txt'):
        assert fact in metadata
    for label in ('api-robots', 'data-robots'):
        entry = next(entry for entry in entries if entry['name'] == label)
        original = (ROOT / entry['path']).read_text()
        assert original.splitlines()[:2] == ['User-agent: *', 'Disallow: /']
    print('Status counts:', dict(sorted(collections.Counter(entry['status'] for entry in entries).items())))
    print(f'{len(entries)} request entries and {len(evidence_paths)} public bodies validated.')
    print(f'{sum(entry.get("redaction_count", 0) for entry in entries)} credential-value replacements verified.')
    print('Provenance, size caps, public artifact scan, catalog facts and restrictive robots replies passed.')
    print('Neither data header check passed. No numerical observation was available to validate.')


def main():
    """Run the requested evidence handling or verification operation."""
    entries = json.loads(LOG.read_text())
    operation = sys.argv[1]
    if operation == 'quarantine':
        quarantine(entries)
    elif operation == 'validate':
        validate(entries)
    else:
        raise ValueError(f'Unknown operation: {operation}')


if __name__ == '__main__':
    main()
