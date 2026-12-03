"""Verify recovery evidence without making network requests."""
import datetime
import hashlib
import json
from pathlib import Path

from probe import LIMIT, screen

ARTIFACTS = Path(__file__).resolve().parent
ROW_DIRECTORY = ARTIFACTS.parent
EXPECTED = {
    'detailed-2022.html': 403,
    'teds-datafiles-2022.html': 403,
    'hhs-2021-tables-profile.json': 200,
    'hhs-admissions-instructions.json': 200,
    'hhs-2023-2024-search.json': 200,
    'hhs-teds-a-profile.json': 200,
}


def validate():
    """Check original bytes, receipts, non-repetition and metadata findings."""
    previous_addresses = set()
    for log in ROW_DIRECTORY.glob('*/requests.jsonl'):
        if log.parent != ARTIFACTS:
            for line in log.read_text().splitlines():
                previous = json.loads(line)
                previous_addresses.add((previous['method'], previous.get('url') or previous['address']))

    receipts = (ARTIFACTS / 'requests.jsonl').read_text().splitlines()
    observed = {}
    for line in receipts:
        receipt = json.loads(line)
        assert receipt['label'] not in observed
        assert (receipt['method'], receipt['url']) not in previous_addresses
        assert receipt.get('error') is None
        assert receipt['url'].startswith('https://')
        requested = datetime.datetime.fromisoformat(receipt['utc'])
        assert requested.utcoffset() == datetime.timedelta(0)
        body = (ARTIFACTS / receipt['path']).read_bytes()
        assert len(body) == receipt['size'] <= LIMIT
        assert hashlib.sha256(body).hexdigest() == receipt['sha256']
        observed[receipt['label']] = receipt['status']
    assert observed == EXPECTED
    files = [path for path in ARTIFACTS.rglob('*') if path.is_file()]
    for path in files:
        screen(path.read_bytes())

    for name in ('hhs-2021-tables-profile.json', 'hhs-admissions-instructions.json',
                 'hhs-teds-a-profile.json'):
        profile = json.loads((ARTIFACTS / 'evidence' / name).read_bytes())
        assert not profile.get('license')
        assert len(profile['metadata']['accessPoints']) == 1
    search = json.loads((ARTIFACTS / 'evidence/hhs-2023-2024-search.json').read_bytes())
    assert len(search['results']) == 100 < search['resultSetSize'] == 806
    for result in search['results']:
        title = result['resource']['name'].casefold()
        if 'treatment episode' in title or 'teds' in title:
            assert not any(year in title for year in ('2023', '2024', '2025'))
    print(f'Passed: {len(receipts)} receipts; {len(files)} credential-screened artifacts; no prior URL repeated.')


if __name__ == '__main__':
    validate()
