"""Replay the exact distinct base-workbook capture identified by the February lookup."""
import json
from urllib.parse import urlsplit
from probe_index import ATTACHMENT, KNOWN_TIMEOUT
from recover_fmr import HOST, RECEIPTS, fetch

LOOKUP_NAME = 'february-resolver'
CAPTURE_TIMESTAMP = '20250131225502'
CAPTURE_NAME = 'fy2025-january-capture'

if __name__ == '__main__':
    # Refuse an off-host redirect, a revision, or the known timed-out capture.
    receipt = json.loads((RECEIPTS / f'{LOOKUP_NAME}.json').read_bytes())
    candidate = receipt['reviewable_redirect']
    expected = f'https://{HOST}/web/{CAPTURE_TIMESTAMP}id_/{ATTACHMENT}'
    if receipt['status'] != 302 or candidate != expected or KNOWN_TIMEOUT in urlsplit(candidate).path:
        raise ValueError('The resolver did not confirm the reviewable alternate base capture')
    fetch(CAPTURE_NAME, candidate)
