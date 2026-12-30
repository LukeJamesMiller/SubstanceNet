"""Run bounded public SAMHSA access tests and preserve response provenance."""
import datetime
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ARTIFACTS = Path(__file__).resolve().parent
LOG = ARTIFACTS / 'requests.jsonl'
LIMIT = 10_000_000
REQUEST_LIMIT = 24
DELAY = 1
FEDERAL_CATALOG_DELAY = 10
FEDERAL_CATALOG_HOST = "catalog.data.gov"
TIMEOUT = 18
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
PATTERNS = [re.compile(pattern) for pattern in (
    rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',
    rb'\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16})\b',
    rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    rb'(?i)(?:api[_-]?key|access[_-]?token|client[_-]?secret)["\x27]?\s*[:=]\s*["\x27][A-Za-z0-9_./+=-]{24,}["\x27]',
)]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Record redirects without contacting destinations automatically."""

    def redirect_request(self, request, response, code, message, headers, url):
        """Leave a redirect as the response to the declared request."""
        return None


def screen(body):
    """Screen published bodies and, for bounded Office files, their members."""
    if any(pattern.search(body) for pattern in PATTERNS):
        raise ValueError('Credential-pattern match; response not saved')
    if zipfile.is_zipfile(io.BytesIO(body)):
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            if sum(member.file_size for member in archive.infolist()) > LIMIT * 10:
                raise ValueError('Archive screening limit exceeded; response not saved')
            for member in archive.infolist():
                if any(pattern.search(archive.read(member)) for pattern in PATTERNS):
                    raise ValueError('Credential-pattern match in archive; response not saved')


def fetch(label, method, address):
    """Make one request and log its outcome, capped length and hash."""
    if LOG.exists() and len(LOG.read_text().splitlines()) >= REQUEST_LIMIT:
        raise ValueError('Source request limit reached')
    destination = ARTIFACTS / 'evidence' / label
    if destination.exists():
        raise ValueError('Evidence already exists')
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    record = dict(label=label, method=method, url=address, utc=started)
    opener = urllib.request.build_opener(NoRedirect())
    request = urllib.request.Request(address, method=method, headers={'User-Agent': USER_AGENT})
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            record['status'] = response.code
            record['headers'] = {key: response.headers[key] for key in (
                'Content-Type', 'Content-Length', 'Content-Disposition', 'Location',
                'Retry-After', 'Last-Modified', 'Content-Encoding', 'ETag') if key in response.headers}
            screen(json.dumps(record['headers']).encode())
            if method == 'GET':
                advertised = response.headers.get('Content-Length')
                if advertised is not None and int(advertised) > LIMIT:
                    raise ValueError('Advertised size exceeds limit; no body saved')
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    raise ValueError('Read limit reached; no body saved')
                screen(body)
                destination.write_bytes(body)
                record.update(path=str(destination.relative_to(ARTIFACTS)), size=len(body),
                              sha256=hashlib.sha256(body).hexdigest())
    except (OSError, ValueError) as error:
        if 'Credential-pattern' in str(error):
            record.pop('headers', None)
        record['error'] = str(error)
    with LOG.open('a') as file:
        file.write(json.dumps(record) + '\n')
    print(label, record.get('status'), record.get('size'), record.get('error'), flush=True)
    hostname = urllib.parse.urlsplit(address).hostname
    required_delay = FEDERAL_CATALOG_DELAY if hostname == FEDERAL_CATALOG_HOST else DELAY
    time.sleep(required_delay)


if __name__ == '__main__':
    fetch(*sys.argv[1:])
