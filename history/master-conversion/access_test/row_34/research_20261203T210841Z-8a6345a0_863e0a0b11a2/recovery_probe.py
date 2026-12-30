"""Retain bounded Delaware bulk-route and BLS documentation evidence."""

import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'research_20261203T022819Z-35c5d659_f0b6a9e2fcce'
LOG = ROOT / 'requests.json'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
TIMEOUT_SECONDS = 15
REQUEST_INTERVAL_SECONDS = 10
BULK = 'https://download.bls.gov/pub/time.series/la/'
DOCUMENTATION = {
    'state-bulk-guide': 'https://www.bls.gov/lau/lausad.htm',
    'api-documentation': 'https://www.bls.gov/developers/',
}
FILES = {
    'delaware': BULK + 'la.data.14.Delaware',
    'series': BULK + 'la.series',
    'area': BULK + 'la.area',
}
CREDENTIALS = re.compile(rb'''(?:sk|pk|tk)\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}|(?:AKIA|ASIA)[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|(?i:["']?(?:api[_-]?key|access[_-]?token|password|client[_-]?secret|licenseKey)["']?\s*[:=]\s*["'][A-Za-z0-9_+/.-]{10,}["'])''')
HEADERS = ('Content-Length', 'Content-Type', 'Content-Range', 'Last-Modified', 'Retry-After')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Stop redirects so no unreviewed host or path is requested."""

    def redirect_request(self, request, response_file, status_code, message, headers, new_url):
        return None


def confirm_prior_evidence(url):
    """Check the applicable verified license and captured robots reply in place."""
    records = json.loads((PRIOR / 'requests.json').read_text())
    robots_url = 'https://' + urllib.parse.urlsplit(url).netloc + '/robots.txt'
    robots = next(entry for entry in records if entry['url'] == robots_url)
    assert 400 <= robots['status'] < 500, 'Changed robots evidence requires rule review'
    assert hashlib.sha256((PRIOR / robots['path']).read_bytes()).hexdigest() == robots['sha256']
    catalog = next(entry for entry in records if entry['name'] == 'federal-catalog-product')
    catalog_body = (PRIOR / catalog['sanitized_path']).read_bytes()
    assert hashlib.sha256(catalog_body).hexdigest() == catalog['sanitized_sha256']
    assert b'https://creativecommons.org/publicdomain/zero/1.0/' in catalog_body
    assert b'LAUS data home page' in catalog_body


def request_once(name, method, url, entries):
    """Make one permitted request, recording allowed headers and any safe bounded body."""
    assert not any(entry['url'] == url and entry['method'] == method for entry in entries)
    confirm_prior_evidence(url)
    time.sleep(REQUEST_INTERVAL_SECONDS)
    requested_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    receipt = {'name': name, 'url': url, 'method': method, 'requested_at': requested_at}
    opener = urllib.request.build_opener(NoRedirect)
    request = urllib.request.Request(url, method=method, headers={'User-Agent': AGENT})
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT_SECONDS)
        except urllib.error.HTTPError as http_error:
            response = http_error
        with response:
            receipt['status'] = response.code
            receipt['headers'] = {field: response.headers[field] for field in HEADERS if field in response.headers}
            if 'Location' in response.headers:
                receipt['redirect'] = 'Not followed; Location withheld pending review.'
            if method == 'GET':
                preserve_body(receipt, response)
    except (OSError, ValueError) as error:
        receipt['error'] = f'{type(error).__name__}: request or bounded body read failed'
    entries.append(receipt)
    LOG.write_text(json.dumps(entries, indent=2) + '\n')
    print(name, method, receipt.get('status'), receipt.get('size'), receipt.get('error'), flush=True)
    return receipt


def preserve_body(receipt, response):
    """Save an exact response only after its size and incidental credentials are checked."""
    length = int(response.headers.get('Content-Length', '0'))
    if length > LIMIT:
        receipt['error'] = 'Advertised body exceeds 10 MB; not read or saved.'
        return
    body = response.read(LIMIT)
    if len(body) == LIMIT and (length != LIMIT or response.read(1)):
        receipt['error'] = 'Body possibly exceeds 10 MB; not saved.'
        return
    if length and len(body) != length:
        receipt['error'] = 'Body length differs from declared Content-Length; not saved.'
        return
    if CREDENTIALS.search(body):
        receipt['error'] = 'Possible embedded credential; withheld from public artifacts.'
        return
    relative_path = Path('evidence') / (receipt['name'] + '.body')
    (ROOT / relative_path).write_bytes(body)
    receipt.update(path=str(relative_path), size=len(body), sha256=hashlib.sha256(body).hexdigest())


def main():
    """Probe only new named routes and do not download a HEAD-denied file."""
    entries = json.loads(LOG.read_text()) if LOG.exists() else []
    for name in sys.argv[1:]:
        if name in DOCUMENTATION:
            request_once(name, 'GET', DOCUMENTATION[name], entries)
            continue
        header = request_once(name, 'HEAD', FILES[name], entries)
        if header.get('status') == 200 and int(header['headers'].get('Content-Length', '0')) <= LIMIT:
            request_once(name, 'GET', FILES[name], entries)


if __name__ == '__main__':
    main()
