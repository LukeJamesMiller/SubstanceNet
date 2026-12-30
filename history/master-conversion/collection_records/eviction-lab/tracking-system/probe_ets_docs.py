"""Retrieve a bounded set of ETS documentation without sign-in or data requests."""
import base64
import datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, HTTPRedirectHandler

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
PUBLISHER_REPOSITORY = 'https://api.github.com/repos/EvictionLab/eviction-lab-website/contents/'
DOCUMENTATION = {
    'live-download-page': 'https://evictionlab.org/eviction-tracking/get-the-data/',
    'live-methods-page': 'https://evictionlab.org/eviction-tracking/methods/',
    'publisher-methods': PUBLISHER_REPOSITORY + 'content/eviction-tracking/methods.md?ref=development',
    'publisher-site-documentation': PUBLISHER_REPOSITORY + 'docs/eviction-tracking-system.md?ref=development',
    'publisher-download-template': PUBLISHER_REPOSITORY + 'themes/evictionlab/layouts/eviction-tracking/downloads.html?ref=development',
    'archived-ets-readme': 'https://api.github.com/repos/EvictionLab/ets-data/readme',
    'archived-ets-license': 'https://api.github.com/repos/EvictionLab/ets-data/license',
    'publisher-baseline-announcement': PUBLISHER_REPOSITORY + 'content/updates/research/new-baseline/index.md?ref=development',
}
TOKEN_PATTERN = re.compile(rb'\b(?:sk\.[A-Za-z0-9_.-]{24,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16})\b')
MAXIMUM_BYTES = 4_000_000
TIMEOUT_SECONDS = 20
USER_AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"


class NoRedirect(HTTPRedirectHandler):
    """Record redirects for review without following them automatically."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Do not follow redirects unreviewed to a new destination."""
        return None


def capture_document(name, address, opener, method="GET"):
    """Record the response without exposing incidental web credentials."""
    receipt = {'name': name, 'url': address, 'method': method, 'user_agent': USER_AGENT, 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        response = opener.open(Request(address, headers={'User-Agent': USER_AGENT}, method=method), timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        response = error
    except (URLError, TimeoutError) as error:
        receipt['error'] = str(error)
        return receipt
    with response:
        receipt['status'] = response.code
        receipt['content_type'] = response.headers.get('Content-Type')
        receipt['content_length'] = response.headers.get('Content-Length')
        if method == 'HEAD':
            return receipt
        original_bytes = response.read(MAXIMUM_BYTES + 1)
    if len(original_bytes) > MAXIMUM_BYTES:
        raise ValueError(f'Documentation exceeded the evidence limit: {name}')
    receipt['bytes'] = len(original_bytes)
    receipt['sha256'] = hashlib.sha256(original_bytes).hexdigest()
    decoded = None
    if response.code == 200 and address.startswith(PUBLISHER_REPOSITORY):
        api_document = json.loads(original_bytes)
        decoded = base64.b64decode(api_document['content'])
        receipt['publisher_blob'] = api_document['sha']
    if TOKEN_PATTERN.search(original_bytes) or (decoded is not None and TOKEN_PATTERN.search(decoded)):
        receipt['body_retained'] = False
        receipt['error'] = 'Credential pattern found; body not copied into candidate evidence.'
        return receipt
    destination = EVIDENCE / (name + '.body')
    destination.write_bytes(original_bytes)
    receipt['body'] = destination.name
    if decoded is not None:
        decoded_destination = EVIDENCE / (name + '.source')
        decoded_destination.write_bytes(decoded)
        receipt['decoded'] = decoded_destination.name
        receipt['decoded_sha256'] = hashlib.sha256(decoded).hexdigest()
    return receipt


def main():
    """Capture each distinct documentation URL once."""
    EVIDENCE.mkdir(exist_ok=True)
    opener = build_opener(NoRedirect())
    with (EVIDENCE / 'requests.jsonl').open('x', encoding='utf-8') as receipts:
        for name, address in DOCUMENTATION.items():
            receipt = capture_document(name, address, opener)
            receipts.write(json.dumps(receipt) + '\n')
            receipts.flush()
            print(name, receipt.get('status'), receipt.get('error', ''))


if __name__ == '__main__':
    main()
