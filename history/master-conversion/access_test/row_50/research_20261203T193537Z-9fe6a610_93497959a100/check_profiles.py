"""Verify retained FCC metadata and calculate a lower bound for full CSV exports."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
PRIOR = ROOT.parent / 'research_20261203T022819Z-35c5d659_04bab0d9fa1c' / 'evidence'
PREVIOUS_PROFILES = ('form477-profile.json', 'form477-dec2018-profile.json')


def verify(receipt_path):
    """Verify a saved body against the public receipt, including sanitized copies."""
    receipt = json.loads(receipt_path.read_bytes())
    assert receipt['address'].startswith('https://') and receipt['retrieved_utc']
    metadata = receipt.get('sanitized', receipt)
    filename = metadata.get('path') or receipt.get('body')
    if not filename:
        assert receipt['method'] == 'HEAD'
        return None
    body = (receipt_path.parent / filename).read_bytes()
    assert len(body) == metadata['bytes'] <= 10_000_000
    assert hashlib.sha256(body).hexdigest() == metadata['sha256']
    return body


def inventory():
    """Count version-specific rows and separator bytes, not unique locations or ZIP bytes."""
    for receipt in sorted(EVIDENCE.glob('*.json')):
        if receipt.name != 'box-redactions.json':
            verify(receipt)
    profiles = list(EVIDENCE.glob('profile-*.json'))
    for filename in PREVIOUS_PROFILES:
        profiles.append(PRIOR / filename)
    assert len(profiles) == 14
    row_total = 0
    separator_total = 0
    for receipt in sorted(profiles):
        profile = json.loads(verify(receipt))
        title = profile['name']
        if '2015' in title or '2016' in title:
            continue
        columns = profile['columns']
        observations = int(columns[0]['cachedContents']['count'])
        print(profile['id'], title, observations, len(columns))
        row_total += observations
        separator_total += observations * (len(columns) - 1)
    print('Cached rows across versions:', row_total)
    print('Full uncompressed CSV comma bytes alone:', separator_total)


if __name__ == '__main__':
    inventory()
