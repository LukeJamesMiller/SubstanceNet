"""Make a bounded, unauthenticated CDC Social Vulnerability Index access-test request."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
from sanitize_website import WEBSITE_PATTERN
import re
import time
import urllib.error
import urllib.parse
import urllib.request

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
REQUEST_LIMIT = 24
BODY_LIMIT = 10_000_000
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
# Reuse the CDC portal, CDC Search, and CDC GIS robots evidence from rows 10, 14, and 24.
HOST_DELAYS = dict.fromkeys(('data.cdc.gov', 'www.atsdr.cdc.gov', 'svi.cdc.gov', 'svi2.cdc.gov', 'search.cdc.gov', 'gis.cdc.gov', 'www.arcgis.com', 'stacks.cdc.gov', 'landscan.ornl.gov', 'www.osti.gov', 'services3.arcgis.com', 'api.datacite.org'), 1.2)
ALLOWED_PATH = re.compile(r'^/(?:|robots\.txt|assets/.*|metadata/.*|licensing|biblio/.*|dataexplorer/biblio/.*|privacy\.html|place-health/.*|data(?:/.*)?|about(?:/.*)?|terms(?:/.*)?|asset.json|webapi/.*|data-downloads/.*|grasp/.*|GISData/.*|svi/.*|svi-data-.*|api/.*|srch/internet/.*|sharing/rest/.*|ZvidGQkLaDJxRSJ2/arcgis/rest/.*|dois/.*|view/cdc/.*)$')
SECRET = re.compile(rb'(?i)\b(?:sk\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}|AKIA[A-Z0-9]{16}|ghp_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b')
KEPT_HEADERS = ('Content-Length', 'Content-Type', 'Content-Encoding', 'Last-Modified', 'Retry-After', 'Location')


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
            entry['headers'] = {}
            for key in KEPT_HEADERS:
                value = response.headers.get(key)
                if value and not SECRET.search(value.encode()) and not WEBSITE_PATTERN.search(value.encode()) and (key != 'Location' or '?' not in value):
                    entry['headers'][key] = value
            if method == 'GET':
                chunks = response.read(BODY_LIMIT + 1)
                if len(chunks) > BODY_LIMIT:
                    raise ValueError('Body exceeds access-test size limit; not saved')
                entry['bytes'] = len(chunks)
                entry['sha256'] = hashlib.sha256(chunks).hexdigest()
                entry['credential_pattern_matches'] = len(SECRET.findall(chunks)) + len(WEBSITE_PATTERN.findall(chunks))
                if entry['credential_pattern_matches']:
                    raise ValueError('Potential credential in body; not written to worktree')
                body = EVIDENCE / f'{label}.body'
                body.write_bytes(chunks)
                entry['body'] = body.name
    except (OSError, ValueError) as error:
        entry['error'] = type(error).__name__
        raise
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
