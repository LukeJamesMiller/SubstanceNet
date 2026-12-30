"""Verify the recovery request receipts without making further network requests."""
import datetime
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

from recovery_probe import LIMIT, screen

ARTIFACTS = Path(__file__).resolve().parent
PRIOR_LOG = ARTIFACTS.parent / 'research_20261203T022819Z-35c5d659_d396bbe929ef/requests.jsonl'
HISTORY_LOG = ARTIFACTS.parent / 'research_20261203T193537Z-9fe6a610_3f91a7f6ae89/requests.jsonl'
REQUEST_LOG = ARTIFACTS / 'requests.jsonl'
EXPECTED_STATUSES = [403, 403, 403, 403, 200, 403, 403, 200]


def load_receipts(log_path):
    """Read a receipt from each line in the specified log."""
    return [json.loads(line) for line in log_path.read_text().splitlines()]


def validate():
    """Verify receipt outcomes, proof of bytes, source scope, and no replays."""
    receipts = load_receipts(REQUEST_LOG)
    earlier_addresses = {receipt['url'] for receipt in load_receipts(PRIOR_LOG)}
    earlier_addresses.update(receipt['address'] for receipt in load_receipts(HISTORY_LOG))
    assert [receipt['status'] for receipt in receipts] == EXPECTED_STATUSES
    assert len({receipt['url'] for receipt in receipts}) == len(receipts)
    evidence_paths = set()
    for receipt in receipts:
        assert receipt['url'] not in earlier_addresses
        address = urlsplit(receipt['url'])
        assert address.scheme == 'https' and address.hostname in (
            'www.samhsa.gov', 'library.samhsa.gov', 'healthdata.gov')
        assert receipt['method'] == 'GET'
        assert datetime.datetime.fromisoformat(receipt['utc']).utcoffset() == datetime.timedelta(0)
        evidence_path = ARTIFACTS / receipt['path']
        evidence_paths.add(evidence_path)
        body = evidence_path.read_bytes()
        assert len(body) == receipt['size'] <= LIMIT
        assert hashlib.sha256(body).hexdigest() == receipt['sha256']
        screen(body)
        screen(json.dumps(receipt).encode())
        if receipt['status'] == 403:
            assert b'<title>403 Forbidden</title>' in body
        else:
            assert isinstance(json.loads(body)['results'], list)
    assert set((ARTIFACTS / 'evidence').iterdir()) == evidence_paths
    broad_catalog = json.loads((ARTIFACTS / 'evidence/federal-catalog-2021-2023.json').read_bytes())
    assert broad_catalog['resultSetSize'] == 431 and len(broad_catalog['results']) == 100
    exact_catalog = json.loads((ARTIFACTS / 'evidence/federal-catalog-exact.json').read_bytes())
    assert exact_catalog['resultSetSize'] == 0 and not exact_catalog['results']
    largest = max(receipt['size'] for receipt in receipts)
    print(f'{len(receipts)} new metadata receipts match saved sizes and hashes. Largest: {largest:,} bytes.')
    print('Six HTTP 403 denials and two metadata responses; no numerical downloads.')
    print('Both catalog counts validated. No duplicate URLs, prior URL replays, or credential-pattern matches.')


if __name__ == '__main__':
    validate()
