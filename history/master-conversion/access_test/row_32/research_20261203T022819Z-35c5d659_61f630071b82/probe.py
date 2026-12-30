"""Make a bounded, unauthenticated CDC PLACES access-test request."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
REQUEST_LIMIT = 24
BODY_LIMIT = 10_000_000
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
# Reuse the recorded CDC data portal and CDC website robots responses from row 10.
HOST_DELAYS = {'data.cdc.gov': 1.1, 'www.cdc.gov': 1.1}
ALLOWED_PATH = re.compile(r'^(?:/(?:api/catalog/v1|api/views/[^/]+\.json|api/v3/views/[^/]+/(?:export\.csv|query\.json)|resource/[^/]+\.json)|/places/[^?]*)$')
SECRET = re.compile(rb'(?i)\b(?:sk\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}|AKIA[A-Z0-9]{16}|ghp_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b')
KEPT_HEADERS = ('Content-Length', 'Content-Type', 'Content-Encoding', 'Last-Modified', 'Retry-After')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep each request at its explicit, robots-reviewed address."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Record the redirect as a response rather than following it."""
        return None


def fetch(label, address, method):
    """Preserve an original bounded response and its retrieval provenance."""
    parsed = urllib.parse.urlsplit(address)
    assert parsed.scheme == 'https' and parsed.netloc in HOST_DELAYS and ALLOWED_PATH.fullmatch(parsed.path)
    request_logs = list(EVIDENCE.glob('*.request.json'))
    assert len(request_logs) < REQUEST_LIMIT
    manifest = EVIDENCE / f'{label}.request.json'
    assert not manifest.exists()
    time.sleep(HOST_DELAYS[parsed.netloc])
    retrieved = datetime.datetime.now(datetime.timezone.utc).isoformat()
    request = urllib.request.Request(address, method=method, headers={'User-Agent': USER_AGENT})
    opener = urllib.request.build_opener(NoRedirect())
    entry = {'url': address, 'method': method, 'retrieved_at_utc': retrieved}
    try:
        try:
            response = opener.open(request, timeout=15)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            entry['status'] = response.status
            entry['headers'] = {key: response.headers[key] for key in KEPT_HEADERS if key in response.headers}
            if method == 'GET':
                chunks = response.read(BODY_LIMIT + 1)
                if len(chunks) > BODY_LIMIT:
                    raise ValueError('Body exceeds access-test size limit; not saved')
                entry['bytes'] = len(chunks)
                entry['sha256'] = hashlib.sha256(chunks).hexdigest()
                entry['credential_pattern_matches'] = len(SECRET.findall(chunks))
                if entry['credential_pattern_matches']:
                    raise ValueError('Potential credential in body; not written to worktree')
                body = EVIDENCE / f'{label}.body'
                body.write_bytes(chunks)
                entry['body'] = body.name
    finally:
        manifest.write_text(json.dumps(entry, indent=2) + '\n')
    print(label, entry.get('status'), entry.get('bytes'), entry.get('headers'))


def main():
    """Run one named test request."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('label')
    parser.add_argument('address')
    parser.add_argument('--head', action='store_true')
    arguments = parser.parse_args()
    assert re.fullmatch(r'[a-z0-9-]+', arguments.label)
    fetch(arguments.label, arguments.address, 'HEAD' if arguments.head else 'GET')


if __name__ == '__main__':
    main()
