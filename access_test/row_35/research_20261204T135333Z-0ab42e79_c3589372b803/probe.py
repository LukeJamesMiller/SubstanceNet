"""Check headers for one owner-supplied QCEW file after checking host robots."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib import error, request, robotparser

DIRECTORY = Path(__file__).resolve().parent
HOST = 'https://drive.usercontent.google.com'
ROBOTS = HOST + '/robots.txt'
DOWNLOAD = HOST + '/download?id=1hZVFTlBHGsgB1GOF5YNvy3WbyHGDouR2&export=download'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
TIMEOUT = 20
ROBOTS_LIMIT = 512 * 1024
HEADER_NAMES = ('Content-Type', 'Content-Length', 'Content-Disposition', 'Accept-Ranges')
SAFE_HEADER = re.compile(r'[a-zA-Z0-9_ .,;="*/\-]+')


class NoRedirect(request.HTTPRedirectHandler):
    """Do not follow an unchecked path or capture redirect credentials."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def inspect(address, method):
    """Record allowlisted headers only and never read the HEAD response body."""
    opener = request.build_opener(NoRedirect)
    result = dict(url=address, method=method, requested_utc=datetime.now(timezone.utc).isoformat())
    try:
        response = opener.open(request.Request(address, headers={'User-Agent': AGENT}, method=method), timeout=TIMEOUT)
    except error.HTTPError as failure:
        response = failure
    except (OSError, error.URLError) as failure:
        result['error_type'] = type(failure).__name__
        return result, None
    with response:
        result['status'] = response.status
        result['redirect_withheld'] = 'Location' in response.headers
        for name in HEADER_NAMES:
            value = response.headers.get(name)
            if value and SAFE_HEADER.fullmatch(value):
                result.setdefault('headers', {})[name] = value
        if method == 'HEAD':
            return result, None
        try:
            body = response.read(ROBOTS_LIMIT + 1)
        except OSError as failure:
            result['read_error_type'] = type(failure).__name__
            return result, None
    result['bytes_read'] = len(body)
    if len(body) > ROBOTS_LIMIT:
        return result, None
    result['sha256'] = hashlib.sha256(body).hexdigest()
    return result, body


def main():
    """Save the robots outcome before testing the permitted data route."""
    robots, body = inspect(ROBOTS, 'GET')
    status = robots.get('status', 0)
    permitted = 400 <= status < 500
    if status == 200 and body is not None:
        # Save only a plain-text robots response, not a website error page.
        if robots.get('headers', {}).get('Content-Type', '').startswith('text/plain'):
            (DIRECTORY / 'drive-usercontent-robots.txt').write_bytes(body)
            rules = robotparser.RobotFileParser()
            rules.parse(body.decode('utf-8').splitlines())
            permitted = rules.can_fetch(AGENT, DOWNLOAD)
    evidence = {'robots': robots, 'permitted': permitted}
    evidence_file = DIRECTORY / 'drive-head.json'
    evidence_file.write_text(json.dumps(evidence, indent=2) + '\n')
    if permitted:
        head, _ = inspect(DOWNLOAD, 'HEAD')
        evidence['head'] = head
        evidence_file.write_text(json.dumps(evidence, indent=2) + '\n')


if __name__ == '__main__':
    main()
