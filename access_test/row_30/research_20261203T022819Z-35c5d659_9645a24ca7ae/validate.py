"""Check this row's documentation provenance, inventory, links and credential patterns."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

from probe import LIMIT, PATTERNS, REQUEST_LIMIT, screen

ARTIFACTS = Path(__file__).resolve().parent
FIELD_NAMES = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files',
    'Terms result', 'Automated access', 'Attribution wording', 'Test fetch',
    'Native geography', 'Area covered', 'Native time step', 'First and last period',
    'Collection period held', 'Release schedule', 'Revisions', 'History kept',
    'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result',
)
EXTRA_PATTERNS = [re.compile(pattern) for pattern in (
    rb'\bAIza[A-Za-z0-9_-]{35}\b', rb'\b(?:xox[baprs]-[A-Za-z0-9-]{20,}|ASIA[A-Z0-9]{16})\b',
    rb'\b(?:sk_live|rk_live)_[A-Za-z0-9]{16,}\b',
)]
RELEASE_IDS = {
    'wtri-ceqa', 'mbah-sf2h', '8c5r-et7h', 'imky-7e98', '8pqk-7wt7', '3uqn-u879', 'mxmm-vz2c',
    'stvm-9k3q', 'mj9n-24tu', 'gcih-8ja6', 'sbxr-dd7f', 'b57x-hkvq', '9uyx-aqen',
    'fyvz-fdsf', 'vyhi-q9v4', 'j5g5-ydt3', 'e2vu-6y6k', '4p2u-z9ym', 'xy4t-vs86',
}


def read_json(relative_path):
    """Parse a saved source metadata response."""
    return json.loads((ARTIFACTS / relative_path).read_bytes())


def main():
    """Check every recorded response and the claims about the catalog inventory."""
    records = []
    for line in (ARTIFACTS / 'requests.jsonl').read_text().splitlines():
        records.append(json.loads(line))
    assert len(records) == REQUEST_LIMIT
    assert len(set(record['url'] for record in records)) == REQUEST_LIMIT
    saved_paths = set()
    largest = 0
    for record in records:
        address = urlsplit(record['url'])
        assert address.scheme == 'https' and address.hostname
        assert not address.username and not address.password
        assert datetime.fromisoformat(record['utc']).utcoffset().total_seconds() == 0
        assert record['status'] in (200, 301, 302, 403) and 'error' not in record
        response_path = ARTIFACTS / record['path']
        assert response_path not in saved_paths and not response_path.is_symlink()
        saved_paths.add(response_path)
        body = response_path.read_bytes()
        assert len(body) == record['size'] <= LIMIT
        assert hashlib.sha256(body).hexdigest() == record['sha256']
        screen(body)
        largest = max(largest, len(body))
    assert saved_paths == set((ARTIFACTS / 'evidence').iterdir())
    for path in ARTIFACTS.rglob('*'):
        if path.is_file():
            body = path.read_bytes()
            pattern_count = sum(len(pattern.findall(body)) for pattern in PATTERNS + EXTRA_PATTERNS)
            assert pattern_count == 0, (path.name, pattern_count)
    guide_text = subprocess.check_output([sys.executable, '-B', str(ARTIFACTS / 'extract_guide.py')])
    assert guide_text.startswith(b'51 screened Flate streams, 12 page content streams')
    assert not any(pattern.search(guide_text) for pattern in PATTERNS + EXTRA_PATTERNS)
    assert b'approved user' in guide_text
    catalog = read_json('evidence/catalog-directory.json')
    assert len(catalog['results']) == catalog['resultSetSize'] == 68
    found = {entry['resource']['id'] for entry in catalog['results']}
    assert RELEASE_IDS <= found
    newer = read_json('evidence/catalog-2025.json')
    assert len(newer['results']) == newer['resultSetSize'] == 56
    broad = read_json('evidence/catalog-facilities.json')
    assert len(broad['results']) == 250 and broad['resultSetSize'] == 521
    record_text = (ARTIFACTS / 'record.md').read_text()
    rows = dict(re.findall(r'^\| ([^|]+?) \| (.*?) \|$', record_text, flags=re.M))
    assert all(rows.get(field_name) for field_name in FIELD_NAMES)
    for target in re.findall(r'\]\(([^)]+)\)', record_text):
        if '://' not in target:
            assert (ARTIFACTS / target.split('#', maxsplit=1)[0]).is_file(), target
    for reference in re.findall(r'\]\[([^\]]+)\]', record_text):
        assert re.search(r'^\[' + re.escape(reference) + r'\]: https://', record_text, flags=re.M), reference
    print(f'{len(FIELD_NAMES)} fields; {len(records)} matched documentation bodies; largest {largest:,} bytes.')
    print('Edition leads, local links, guide screen and artifact credential scans passed. No live data test.')


if __name__ == '__main__':
    main()
