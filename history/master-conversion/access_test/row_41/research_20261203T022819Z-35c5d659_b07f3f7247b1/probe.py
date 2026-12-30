"""Bound, screen, and log one official FHFA request without following redirects."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import urllib.error
import urllib.parse
import urllib.request
from urllib.robotparser import RobotFileParser

ARTIFACTS = Path(__file__).resolve().parent
LIMIT = 10_000_000
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
PATTERNS = (
    rb'(?:sk|pk)\.eyJ[A-Za-z0-9_=-]+\.[A-Za-z0-9_=-]+',
    rb'AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{35}|gh[pousr]_[A-Za-z0-9_]{30,}',
    rb'(?i)(?:access[_-]?token|client[_-]?secret|api[_-]?key)["\']?\s*[:=]\s*["\'][A-Za-z0-9_./+=-]{16,}["\']',
)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Log redirects before permitting a separate request to the target."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        """Leave a redirect as a recorded HTTP response."""
        return None


def scan(payload):
    """Count candidate secrets without exposing them to logs."""
    return sum(len(re.findall(pattern, payload)) for pattern in PATTERNS)


def check_robots(address, entries):
    """Require a recorded applicable robots response before any other request."""
    parsed = urllib.parse.urlsplit(address)
    robots_address = f'{parsed.scheme}://{parsed.netloc}/robots.txt'
    if address == robots_address:
        return
    matches = [entry for entry in entries if entry['url'] == robots_address]
    if not matches:
        raise SystemExit('No applicable robots request on record')
    robots = matches[-1]
    status = robots.get('status', 0)
    if 400 <= status <= 499:
        return
    if not (200 <= status <= 299 and robots.get('body')):
        raise SystemExit('No usable robots response')
    parser = RobotFileParser()
    parser.parse((ARTIFACTS / robots['body']).read_text(errors='replace').splitlines())
    if not parser.can_fetch(AGENT, address):
        raise SystemExit('Robots excludes path')


def main():
    """Capture the request metadata and retain only screened, bounded evidence."""
    arguments = argparse.ArgumentParser()
    arguments.add_argument('name')
    arguments.add_argument('url')
    arguments.add_argument('--method', choices=['GET', 'HEAD'], default='GET')
    parsed = arguments.parse_args()
    if not re.fullmatch(r'[a-z0-9-]+', parsed.name):
        raise SystemExit('Invalid artifact name')
    if scan(parsed.url.encode()):
        raise SystemExit('Potential credential in URL')
    log_path = ARTIFACTS / 'requests.json'
    entries = json.loads(log_path.read_text()) if log_path.exists() else []
    if any(entry['name'] == parsed.name for entry in entries):
        raise SystemExit('Duplicate request name')
    check_robots(parsed.url, entries)
    entry = {'name': parsed.name, 'method': parsed.method, 'url': parsed.url,
             'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    opener = urllib.request.build_opener(NoRedirect())
    request = urllib.request.Request(parsed.url, headers={'User-Agent': AGENT}, method=parsed.method)
    try:
        try:
            response = opener.open(request, timeout=15)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            entry['status'] = response.status
            entry['headers'] = {}
            for name in ('Content-Type', 'Content-Length', 'Content-Range', 'Last-Modified', 'Location', 'Retry-After'):
                value = response.headers.get(name)
                if value is not None and not scan(value.encode()):
                    entry['headers'][name.lower()] = value
            if parsed.method == 'GET':
                length = response.headers.get('Content-Length', '')
                if length.isdecimal() and int(length) > LIMIT:
                    raise ValueError('Advertised body exceeds size cap; not read')
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    raise ValueError('Stream exceeds size cap; not saved')
                hits = scan(body)
                if hits:
                    raise ValueError(f'{hits} potential credential occurrences; body withheld')
                filename = f'{parsed.name}.body'
                (ARTIFACTS / filename).write_bytes(body)
                entry.update(body=filename, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    except (OSError, ValueError) as error:
        error_text = str(error)
        entry['error'] = error_text if not scan(error_text.encode()) else type(error).__name__
    entries.append(entry)
    log_path.write_text(json.dumps(entries, indent=2) + '\n')
    print(json.dumps(entry))


if __name__ == '__main__':
    main()
