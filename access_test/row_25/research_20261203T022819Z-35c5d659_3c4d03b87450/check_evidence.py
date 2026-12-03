"""Check provenance, scope, crawl delay, and redactions for the USC follow-up."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from probe import ALLOWED_HOST, HOST_CRAWL_DELAYS, MAX_BYTES, PRIOR_LOG, SECRET_PATTERN
from sanitize_index import FACET_NONCE, INDEX_LABELS, QUARANTINE, REDACTION

ROOT = Path(__file__).resolve().parent
RECEIPTS = ROOT / 'requests.jsonl'
EXPECTED_COUNT = 9
INDEX_ENTRY = re.compile(rb'class="entry-title"')
INDEX_COUNTS = {'usc-optic-research': 20, 'usc-optic-research-page-2': 9}


def check_evidence():
    """Check receipts and compare sanitized evidence against its private originals."""
    receipts = [json.loads(line) for line in RECEIPTS.read_text().splitlines()]
    prior_receipts = [json.loads(line) for line in PRIOR_LOG.read_text().splitlines()]
    prior_times = []
    for receipt in prior_receipts:
        if urlsplit(receipt['address']).hostname == ALLOWED_HOST:
            prior_times.append(datetime.fromisoformat(receipt['time_utc']))
    previous = max(prior_times)
    addresses = set()
    evidence_names = set()
    redaction_count = 0
    minimum_interval = float('inf')
    assert len(receipts) == EXPECTED_COUNT
    for receipt in receipts:
        parsed = urlsplit(receipt['address'])
        assert parsed.scheme == 'https' and parsed.hostname == ALLOWED_HOST
        assert parsed.path.startswith('/research/') and receipt['method'] == 'GET'
        assert receipt['address'] not in addresses, 'Duplicate request'
        addresses.add(receipt['address'])
        assert receipt['status'] == 200 and receipt['content-type'].startswith('text/html')
        started = datetime.fromisoformat(receipt['time_utc'])
        interval = (started - previous).total_seconds()
        minimum_interval = min(minimum_interval, interval)
        assert interval >= HOST_CRAWL_DELAYS[ALLOWED_HOST], 'Crawl-delay violation'
        previous = started
        evidence_names.add(receipt['body'])
        body = (ROOT / receipt['body']).read_bytes()
        assert len(body) == receipt['bytes'] <= MAX_BYTES
        assert sha256(body).hexdigest() == receipt['sha256']
        assert not SECRET_PATTERN.search(body) and not FACET_NONCE.search(body)
        if receipt['label'] in INDEX_LABELS:
            assert len(INDEX_ENTRY.findall(body)) == INDEX_COUNTS[receipt['label']]
            private_copy = QUARANTINE / receipt['original_sha256']
            assert (QUARANTINE.stat().st_mode & 0o077) == 0
            assert (private_copy.stat().st_mode & 0o077) == 0
            original = private_copy.read_bytes()
            assert len(original) == receipt['original_bytes'] <= MAX_BYTES
            assert sha256(original).hexdigest() == receipt['original_sha256']
            sanitized, count = FACET_NONCE.subn(REDACTION, original)
            assert count == receipt['redaction_count'] == 1 and sanitized == body
            redaction_count += count
    assert evidence_names == {path.name for path in ROOT.glob('*.body')}
    assert redaction_count == len(INDEX_LABELS)
    for path in ROOT.iterdir():
        if path.is_file():
            body = path.read_bytes()
            assert not SECRET_PATTERN.search(body) and not FACET_NONCE.search(body)
    print(f'{len(receipts)} receipts verified; {sum(INDEX_COUNTS.values())} index entries; '
          f'shortest USC request interval {minimum_interval:.6f} seconds; '
          f'{redaction_count} minimal redactions verified; '
          f'largest original {max(receipt.get("original_bytes", receipt["bytes"]) for receipt in receipts):,} bytes.')


if __name__ == '__main__':
    check_evidence()
