"""Check new SAMHSA documentation URLs without fetching numerical files."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

OUTPUT = Path(__file__).resolve().parent
HOST = 'https://www.samhsa.gov'
SERIES = '/data/data-we-collect/teds-treatment-episode-data-set/'
BOOKS = '/data/system/files/media-puf-file/'
REQUESTS = (
    ('aggregate-2024.html', SERIES + 'annual-report/2024'),
    ('codebook-2024', BOOKS + 'TEDS-A-2024-DS0001-info-codebook_v1_0.pdf'),
    ('codebook-2006-2023', BOOKS + 'teds-a-2006_2023-ds0001-info-codebook_v1.pdf'),
)
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
SECRET = re.compile(rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{8,}|(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Leave any redirects unvisited until access rules can be evaluated."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        """Return no replacement request."""
        return None


def fetch_document(opener, label, url):
    """Save a bounded documentation response with time, hash and status."""
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    receipt = {'url': url, 'method': 'GET', 'request_started_utc': start, 'label': label}
    request = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
    try:
        try:
            response = opener.open(request, timeout=15)
        except urllib.error.HTTPError as response_error:
            response = response_error
        with response:
            receipt['status'] = response.status
            receipt['content_type'] = response.headers.get('Content-Type')
            receipt['declared_length'] = response.headers.get('Content-Length')
            redirect = response.headers.get('Location')
            if redirect:
                destination = urlsplit(redirect)
                receipt['redirect_host'] = destination.hostname
                receipt['redirect_path'] = destination.path if not SECRET.search(destination.path.encode()) else 'withheld'
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                receipt['error'] = 'Exceeded documentation body bound; not saved.'
            elif SECRET.search(body):
                receipt['error'] = 'Credential pattern in response; not saved.'
            else:
                if body.startswith(b'%PDF-'):
                    label += '.pdf'
                elif not label.endswith('.html'):
                    label += '.html'
                receipt.update(path=label, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
                (OUTPUT / label).write_bytes(body)
    except (OSError, ValueError) as error:
        receipt['error'] = type(error).__name__
    receipt['response_finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return receipt


def main():
    """Run only the preselected new documentation requests, once each."""
    opener = urllib.request.build_opener(NoRedirect())
    with (OUTPUT / 'requests.jsonl').open('x') as log:
        for label, path in REQUESTS:
            receipt = fetch_document(opener, label, HOST + path)
            log.write(json.dumps(receipt) + '\n')
            log.flush()
            print(json.dumps(receipt), flush=True)
            # No SAMHSA rate limit was readable. Space the bounded requests.
            time.sleep(2)


if __name__ == '__main__':
    main()
