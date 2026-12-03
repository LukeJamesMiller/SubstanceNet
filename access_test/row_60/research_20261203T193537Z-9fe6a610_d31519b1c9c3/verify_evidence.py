"""Verify the Q-023 evidence without another network request."""

from datetime import datetime
import json
import re

from probe_head import (EXPECTED_SIZE, HERE, OBJECT_PATH, PRIOR, PUBLIC_ADDRESS,
                        STORAGE, WITHHELD, check_prerequisites)

HISTORICAL = HERE.parent / 'research_20261203T022819Z-35c5d659_106db9bbf806'
HISTORICAL_RECEIPTS = (PRIOR / 'us-counties-2020-head.json', PRIOR / 'us-counties-2021-head.json',
                       HISTORICAL / 'october-13-2021-counties-head.json')
ARTIFACTS = {'probe_head.py', 'verify_evidence.py', 'supplement.md', 'broker-head.json',
             'storage-head.json'}
SIGNED_OR_SECRET = re.compile(
    rb'(?:[?&](?:X-Amz-[\w-]+|AWSAccessKeyId|Signature|Expires|token)=[^\s"\']+'
    rb'|\b(?:ASIA|AKIA)[A-Z0-9]{16}\b|\b(?:pk|sk|tk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'
    rb'|\b(?:github_pat_|gh[pousr]_|AIza)[A-Za-z0-9_-]{20,})', re.IGNORECASE,
)
COMMON_FIELDS = {'method', 'retrieved_utc', 'status', 'body', 'bytes', 'sha256', 'media_type',
                 'reported_content_length', 'destination_host', 'destination_path', 'query'}


def read_head(name, address_field):
    """Validate the exact sanitized fields and confirm no body was retained."""
    receipt = json.loads((HERE / name).read_text())
    assert set(receipt) == COMMON_FIELDS | {address_field}
    assert receipt[address_field] == PUBLIC_ADDRESS and receipt['method'] == 'HEAD'
    assert receipt['destination_host'] == STORAGE and receipt['destination_path'] == OBJECT_PATH
    assert receipt['query'] == WITHHELD
    for body_field in ('body', 'bytes', 'sha256'):
        assert receipt[body_field] is None
    return receipt


def main():
    """Check route, dates, headers, artifact scope and credential patterns."""
    check_prerequisites()
    print('PASS: archived Meta license and CSV identity; both applicable robots bodies and receipts.')
    broker = read_head('broker-head.json', 'address')
    storage = read_head('storage-head.json', 'public_request')
    assert broker['status'] == 302 and broker['media_type'] == 'text/html'
    assert storage['status'] == 200 and storage['media_type'] == 'text/csv'
    assert storage['reported_content_length'] == EXPECTED_SIZE
    broker_time = datetime.fromisoformat(broker['retrieved_utc'])
    storage_time = datetime.fromisoformat(storage['retrieved_utc'])
    assert broker_time.strftime('%z') == storage_time.strftime('%z') == '+0000'
    assert broker_time < storage_time
    print('PASS: ordered UTC receipts, broker HTTP 302, storage HTTP 200 and 245,352,210 advertised bytes.')
    for receipt_path in HISTORICAL_RECEIPTS:
        receipt = json.loads(receipt_path.read_text())
        assert receipt['method'] == 'HEAD' and receipt['status'] == 404 and receipt['body'] is None
    assert {path.name for path in HERE.iterdir()} == ARTIFACTS
    print('PASS: three historical HTTP 404 receipts retained; only two new HEAD receipts and no data bodies.')
    for name in ARTIFACTS:
        assert not SIGNED_OR_SECRET.search((HERE / name).read_bytes()), f'Credential pattern in {name}'
    print('PASS: no credential pattern matched the five new artifacts.')


if __name__ == '__main__':
    main()
