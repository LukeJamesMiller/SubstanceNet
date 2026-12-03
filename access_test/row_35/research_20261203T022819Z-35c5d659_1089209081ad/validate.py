"""Validate QCEW provenance, policy checks and sanitized publishable evidence."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
from urllib.parse import urlsplit

from probe import APPROVED_DATA, CRAWL_INTERVAL_SECONDS, LIMIT, LOG, PRIOR, ROOT, TARGETS
from screen import credential_values, redact, sha256

RECORD = ROOT / 'record.md'
REQUEST_LIMIT = 24
EXPECTED_FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
    'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
    'Native geography', 'Area covered', 'Native time step', 'First and last period',
    'Collection period held', 'Release schedule', 'Revisions', 'History kept',
    'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result',
)
METADATA_FACTS = (
    b'DOL-BLS-135', b'https://creativecommons.org/publicdomain/zero/1.0/',
    b'covering 98 percent of U.S. jobs', b'county, MSA, state and national levels by industry',
    b'http://www.bls.gov/cew/data', b'U.S. Department of Labor Bureau of Labor Statistics',
)


def validate_reply(entry, private_values):
    """Verify the stored bytes, provenance and, when applicable, header-only result."""
    method, address, kind = TARGETS[entry['name']]
    assert (entry['method'], entry['url'], entry['kind']) == (method, address, kind)
    assert entry['requested_at'].endswith('+00:00')
    if method == 'HEAD':
        assert entry['status'] == 403 and entry['headers']['Content-Type'] == 'text/html'
        assert entry['headers']['Content-Length'] == '1325'
        assert 'path' not in entry and 'sanitized_path' not in entry
        return None
    if 'status' not in entry:
        assert entry['error'].startswith('URLError:') and 'path' not in entry
        return None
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
    return public_path


def validate_policy(entries):
    """Verify license scope, crawl delay, and restrictive host rules."""
    by_name = {entry['name']: entry for entry in entries}
    catalog = by_name['catalog-bls']
    assert catalog['status'] == 200
    metadata = (ROOT / catalog['sanitized_path']).read_bytes()
    for fact in METADATA_FACTS:
        assert fact in metadata
    assert metadata.count(b'https://creativecommons.org/publicdomain/zero/1.0/') >= 2
    wrong_product = (ROOT / by_name['catalog-alternate']['sanitized_path']).read_bytes()
    assert b'California Employment Development Department' in wrong_product
    assert by_name['catalog-search']['status'] == 403
    assert b'API_KEY_MISSING' in (ROOT / by_name['catalog-search']['path']).read_bytes()
    prior = json.loads((PRIOR / 'requests.json').read_text())
    for label in ('data-robots', 'api-robots'):
        reply = next(entry for entry in prior if entry['name'] == label)
        assert reply['status'] == 200
        body = (PRIOR / reply['path']).read_bytes()
        assert sha256(body) == reply['sha256']
        assert body.decode().splitlines()[:2] == ['User-agent: *', 'Disallow: /']
        assert all(urlsplit(entry['url']).netloc != urlsplit(reply['url']).netloc for entry in entries)
    catalog_times = [datetime.fromisoformat(entry['requested_at']) for entry in entries
                     if urlsplit(entry['url']).netloc == 'catalog.data.gov']
    assert len(catalog_times) == 4
    for previous, following in zip(catalog_times, catalog_times[1:]):
        assert (following - previous).total_seconds() >= CRAWL_INTERVAL_SECONDS
    assert {entry['name'] for entry in entries if entry['kind'] == 'data'} == APPROVED_DATA
    assert all(by_name[name]['requested_at'] > catalog['requested_at'] for name in APPROVED_DATA)


def main():
    """Validate each local artifact without performing another network request."""
    entries = json.loads(LOG.read_text())
    assert len(entries) == len({entry['url'] for entry in entries}) == len(TARGETS) <= REQUEST_LIMIT
    assert len({entry['name'] for entry in entries}) == len(entries)
    private_values = set()
    public_paths = set()
    for entry in entries:
        public_path = validate_reply(entry, private_values)
        if public_path:
            public_paths.add(public_path)
    assert public_paths == set((ROOT / 'evidence').glob('*.body'))
    for artifact in ROOT.rglob('*'):
        if artifact.is_file():
            contents = artifact.read_bytes()
            assert not credential_values(contents), artifact
            assert not any(value in contents for value in private_values), artifact
    validate_policy(entries)
    record_lines = RECORD.read_text().split('## Technical follow-up', 1)[0].splitlines()
    fields = [line for line in record_lines if line.startswith('| ') and ' | ' in line][2:]
    assert tuple(line.split('|')[1].strip() for line in fields) == EXPECTED_FIELDS
    assert all(line.split('|')[2].strip() for line in fields)
    status = Counter(str(entry.get('status', 'connection error')) for entry in entries)
    print('Outcomes:', dict(sorted(status.items())))
    print(f'{len(entries)} entries and {len(public_paths)} public evidence bodies verified.')
    print(f'{sum(entry.get("redaction_count", 0) for entry in entries)} credential-value replacements verified.')
    print(f'{len(fields)} nonempty section 2.5 fields. No prohibited-host requests.')
    print('Verified product license, crawl delay, size caps, HEAD replies and public artifact scan.')


if __name__ == '__main__':
    main()
