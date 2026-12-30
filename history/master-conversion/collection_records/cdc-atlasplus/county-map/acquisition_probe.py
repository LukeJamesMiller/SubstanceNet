"""Save bounded, source-local CDC AtlasPlus route receipts without following redirects."""
from datetime import datetime, UTC
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, HTTPRedirectHandler, build_opener

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
HOSTS = {'gis.cdc.gov', 'data.cdc.gov', 'www.cdc.gov'}
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
BYTE_LIMIT = 10_000_000
TIMEOUT = 35
PATTERN = re.compile(rb'\b(?:sk\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})')


class NoRedirect(HTTPRedirectHandler):
    """Record redirect status without contacting an unreviewed path."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def fetch(label, address, referer=None):
    """Fetch one approved path, retain bytes and hash, and record failures separately."""
    parsed = urlparse(address)
    assert parsed.scheme == 'https' and parsed.netloc in HOSTS
    assert re.fullmatch(r'[a-z0-9-]+', label)
    EVIDENCE.mkdir(exist_ok=True)
    receipt_path = EVIDENCE / f'{label}.json'
    assert not receipt_path.exists(), 'Already attempted this evidence label'
    receipt = {'url': address, 'requested_utc': datetime.now(UTC).isoformat(), 'method': 'GET'}
    headers = {'User-Agent': USER_AGENT}
    if referer:
        receipt['referer'] = referer
        headers.update({'Referer': referer, 'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json, text/javascript, */*; q=0.01'})
    try:
        try:
            response = build_opener(NoRedirect()).open(Request(address, headers=headers), timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt.update(status=response.code, content_type=response.headers.get('Content-Type'),
                           content_length=response.headers.get('Content-Length'), location=response.headers.get('Location'))
            body = response.read(BYTE_LIMIT + 1)
        if len(body) > BYTE_LIMIT:
            receipt['error'] = 'Body exceeded probe cap; no payload saved'
        else:
            receipt.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
            if PATTERN.search(body):
                receipt['error'] = 'Potential credential detected; body not saved or emitted'
            else:
                body_path = EVIDENCE / f'{label}.body'
                body_path.write_bytes(body)
                receipt['body'] = body_path.name
    except (URLError, OSError) as error:
        receipt['error'] = f'{type(error).__name__}: {error}'
    finally:
        receipt['finished_utc'] = datetime.now(UTC).isoformat()
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(label, receipt.get('status'), receipt.get('bytes'), receipt.get('error', ''), flush=True)
    return receipt


if __name__ == '__main__':
    fetch(*sys.argv[1:])
