"""Validate row 35 recovery receipts without making network requests."""
from datetime import datetime
import json
from urllib.parse import urlsplit

from probe import MAX_BYTES, PRIOR, PRIOR_ROBOTS, RECEIPTS, ROOT, TESTS, WAIT, load_screen


def main():
    """Verify authorization evidence, no repeated routes, and receipt integrity."""
    screen = load_screen()
    catalog = (PRIOR / 'evidence/catalog-bls.sanitized.body').read_bytes()
    assert screen.sha256(catalog) == '7d18ff24277257cc8a9fb99d5c9be8850ed001f381c16531c21900c574647d32'
    assert b'https://creativecommons.org/publicdomain/zero/1.0/' in catalog
    historical = json.loads(PRIOR_ROBOTS.read_text())
    for host_name, expected_status in [('www.bls.gov', 403), ('data.bls.gov', 200), ('api.bls.gov', 200)]:
        robot = next(item for item in historical if item['url'] == f'https://{host_name}/robots.txt')
        assert robot['status'] == expected_status
        body = (PRIOR_ROBOTS.parent / robot['path']).read_bytes()
        assert screen.sha256(body) == robot['sha256']
        if expected_status == 200:
            assert b'User-agent: *' in body and b'Disallow: /' in body
    previous_addresses = {item['url'] for item in json.loads((PRIOR / 'requests.json').read_text())}
    receipts = json.loads(RECEIPTS.read_text())
    assert len(receipts) == len(TESTS) == 3
    previous_time = None
    for receipt, (label, method, address) in zip(receipts, TESTS):
        assert (receipt['label'], receipt['method'], receipt['url']) == (label, method, address)
        assert address not in previous_addresses and urlsplit(address).hostname == 'www.bls.gov'
        requested = datetime.fromisoformat(receipt['requested_at_utc'])
        assert requested.utcoffset().total_seconds() == 0
        if previous_time is not None:
            assert (requested - previous_time).total_seconds() >= WAIT
        previous_time = requested
        assert receipt['status'] == 403
        assert receipt['headers'] == {'Content-Type': 'text/html', 'Content-Length': '1325'}
        if method == 'GET':
            body = (ROOT / receipt['path']).read_bytes()
            assert screen.sha256(body) == receipt['sha256']
            assert len(body) == receipt['bytes'] <= MAX_BYTES
            assert not screen.credential_values(body)
            assert 'redaction' not in receipt
        else:
            assert 'path' not in receipt
    print('PASS: three new request receipts; prior CC0 and robots evidence verified; one original denial body verified and screened; no data bodies or requests to excluded hosts.')


if __name__ == '__main__':
    main()
