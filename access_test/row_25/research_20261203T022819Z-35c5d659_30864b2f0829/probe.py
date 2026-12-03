"""Capture bounded official policy-documentation requests, without redirects."""
from urllib.robotparser import RobotFileParser
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from sanitize_evidence import sanitize_body

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 10_000_000
TIMEOUT = 12
HOST_CRAWL_DELAYS = {}
DEFAULT_INTERVAL = 10
ARTICLE_ROUTES = {
    'https://www.nber.org': [('nber-31142', '/papers/w31142'), ('nber-33105', '/papers/w33105')],
    'https://onlinelibrary.wiley.com': [('wiley-hec-4446', '/doi/full/10.1002/hec.4446')],
}
ROBOTS_PATH = '/robots.txt'
PRODUCT = 'SubstanceNet-collector'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
SECRET_PATTERN = re.compile(rb'\b(?:sk\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{15,}|AIza[A-Za-z0-9_-]{35}|AKIA[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{30,})\b')
LOG = ROOT / 'requests.jsonl'



class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Require review of a redirect and the redirected host's robots first."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Return no redirected request."""
        return None


def honor_crawl_delay(address):
    """Wait for the documented host interval using earlier sequential requests."""
    hostname = urlsplit(address).hostname
    combined_lines = LOG.read_text().splitlines() if LOG.exists() else []
    for line in reversed(combined_lines):
        previous = json.loads(line)
        if urlsplit(previous['address']).hostname != hostname:
            continue
        previous_start = datetime.fromisoformat(previous['time_utc'])
        elapsed = (datetime.now(timezone.utc) - previous_start).total_seconds()
        time.sleep(max(0, HOST_CRAWL_DELAYS.get(hostname, DEFAULT_INTERVAL) - elapsed))
        return


def download(method, label, address):
    """Capture a single response and its provenance; never follow redirects."""
    honor_crawl_delay(address)
    request = urllib.request.Request(address, method=method, headers={'User-Agent': USER_AGENT})
    record = {'method': method, 'address': address, 'label': label,
              'time_utc': datetime.now(timezone.utc).isoformat()}
    opener = urllib.request.build_opener(NoRedirect())
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            record['status'] = response.code
            for header in ('Content-Type', 'Content-Length', 'Location', 'Last-Modified', 'Allow', 'Retry-After'):
                value = response.headers.get(header)
                if value is not None:
                    if SECRET_PATTERN.search(value.encode()) or (header == 'Location' and (urlsplit(value).query or urlsplit(value).fragment)):
                        value = '[credential not recorded]'
                    record[header.lower()] = value
            if method == 'GET':
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError('Body exceeded access-test cap')
                if SECRET_PATTERN.search(body):
                    # Do not write any response with a detected credential into the worktree.
                    private_directory = Path.home() / '.substancenet-row-25-quarantine'
                    private_directory.mkdir(mode=0o700, exist_ok=True)
                    private_directory.chmod(0o700)
                    name = hashlib.sha256(body).hexdigest()
                    private_path = private_directory / name
                    private_path.touch(mode=0o600, exist_ok=True)
                    private_path.write_bytes(body)
                    record['redaction_count'] = len(SECRET_PATTERN.findall(body))
                    record['original_sha256'] = name
                    record['original_bytes'] = len(body)
                    body = SECRET_PATTERN.sub(b'[incidental credential redacted]', body)
                    label += '.sanitized'
                sanitized = sanitize_body(label, body, record)
                if sanitized != body:
                    body = sanitized
                    label += '.sanitized'
                target = ROOT / (label + '.body')
                with target.open('xb') as output:
                    output.write(body)
                record['body'] = target.name
                record['sha256'] = hashlib.sha256(body).hexdigest()
                record['bytes'] = len(body)
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        record['error'] = type(error).__name__
    with LOG.open('a') as stream:
        stream.write(json.dumps(record) + '\n')
    return record


def check_article_routes():
    """Check robots first, then only the three linked documentation pages."""
    if LOG.exists():
        raise RuntimeError('This bounded probe already has receipts; do not repeat it')
    for base, articles in ARTICLE_ROUTES.items():
        host = urlsplit(base).hostname
        robots = download('GET', f'{host}-robots', base + ROBOTS_PATH)
        status = robots.get('status', 0)
        successful = 200 <= status < 300
        unavailable = 400 <= status < 500
        if 'error' in robots or not (successful or unavailable):
            continue
        parser = RobotFileParser()
        if successful:
            lines = (ROOT / robots['body']).read_text(errors='replace').splitlines()
            parser.parse(lines)
            delay = parser.crawl_delay(PRODUCT)
            rate = parser.request_rate(PRODUCT)
            interval = max(DEFAULT_INTERVAL, delay or 0)
            if rate and rate.requests:
                interval = max(interval, rate.seconds / rate.requests)
            HOST_CRAWL_DELAYS[host] = interval
        for label, path in articles:
            address = base + path
            if unavailable or parser.can_fetch(PRODUCT, address):
                receipt = download('GET', label, address)
                if receipt.get('status', 0) in (429, 503) or 'retry-after' in receipt:
                    break


if __name__ == '__main__':
    check_article_routes()
