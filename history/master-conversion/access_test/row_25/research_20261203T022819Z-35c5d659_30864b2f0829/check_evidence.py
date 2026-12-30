"""Validate receipts, saved evidence, and redactions without contacting sources."""
from datetime import datetime
import hashlib
import json
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from probe import DEFAULT_INTERVAL, MAX_BYTES, PRODUCT, SECRET_PATTERN
from sanitize_evidence import LOG, PRIVATE, ROOT, sanitize_body

EXPECTED = {
    'www.nber.org-robots': 200,
    'nber-31142': 200,
    'nber-33105': 200,
    'onlinelibrary.wiley.com-robots': 200,
    'wiley-hec-4446': 403,
    'nber-31142-pdf': 200,
    'nber-33105-pdf': 200,
}
PDF_PAGES = {'nber-31142-pdf': 70, 'nber-33105-pdf': 58}
REDACTIONS = {'nber-31142': 2, 'nber-33105': 2, 'wiley-hec-4446': 10}


def validate_receipts():
    """Check counts, outcomes, route compliance, hashes, and absence of incidental values."""
    receipts = [json.loads(line) for line in LOG.read_text().splitlines()]
    assert len(receipts) == len(EXPECTED)
    assert {entry['label']: entry['status'] for entry in receipts} == EXPECTED
    assert len({entry['address'] for entry in receipts}) == len(receipts)
    saved_count = 0
    previous_by_host = {}
    robots_by_host = {}
    for receipt in receipts:
        label = receipt['label']
        address = receipt['address']
        host = urlsplit(address).hostname
        started = datetime.fromisoformat(receipt['time_utc'])
        assert started.utcoffset().total_seconds() == 0
        assert 0 < receipt['bytes'] <= MAX_BYTES
        assert 'error' not in receipt
        if host in previous_by_host:
            assert (started - previous_by_host[host]).total_seconds() >= DEFAULT_INTERVAL
        previous_by_host[host] = started
        if label.endswith('-robots'):
            parser = RobotFileParser()
            parser.parse((ROOT / receipt['body']).read_text().splitlines())
            robots_by_host[host] = parser
        else:
            assert robots_by_host[host].can_fetch(PRODUCT, address)
        if label in PDF_PAGES:
            assert 'body' not in receipt and receipt['content-type'] == 'application/pdf'
            assert receipt['extracted_pages'] == PDF_PAGES[label]
            assert 1 in receipt['matching_pages']
            continue
        body = (ROOT / receipt['body']).read_bytes()
        assert len(body) == receipt['bytes']
        assert hashlib.sha256(body).hexdigest() == receipt['sha256']
        saved_count += 1
        if label not in REDACTIONS:
            continue
        assert PRIVATE.stat().st_mode & 0o777 == 0o700
        private_body = (PRIVATE / receipt['original_sha256']).read_bytes()
        assert len(private_body) == receipt['original_bytes'] <= MAX_BYTES
        assert hashlib.sha256(private_body).hexdigest() == receipt['original_sha256']
        regenerated_receipt = {}
        assert sanitize_body(label, private_body, regenerated_receipt) == body
        assert regenerated_receipt['redaction_count'] == receipt['redaction_count'] == REDACTIONS[label]
    assert saved_count == 5
    for path in ROOT.iterdir():
        if path.is_file():
            assert not SECRET_PATTERN.search(path.read_bytes()), path.name
    print('Passed: seven distinct receipts, expected statuses, robots and intervals, five saved body hashes, three private hashes and exact sanitized replays, two PDF extraction results, size cap, and pattern scan.')


if __name__ == '__main__':
    validate_receipts()
