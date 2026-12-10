"""Capture bounded public metadata and documentary evidence for HIDTA row 8."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

EVIDENCE = Path('evidence')
LIMIT = 9_999_999
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
CREDENTIAL = re.compile(rb'(?<![\w])sk\.eyJ[\w.-]+|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}')


class NoRedirect(HTTPRedirectHandler):
    """Leave redirects unvisited until destination scope and rules are reviewed."""

    def redirect_request(self, request, response, code, message, headers, newurl):
        """Decline automatic redirects."""
        return None


def capture(name, address):
    """Save an unmodified bounded response body and receipt in private staging."""
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', name):
        raise ValueError('Invalid output name')
    parsed = urlsplit(address)
    if parsed.scheme != 'https' or parsed.username or parsed.password:
        raise ValueError('An HTTPS route without credentials is required')
    if parsed.hostname == 'archive.org' or parsed.hostname.endswith('.archive.org'):
        raise ValueError('Archive.org is not assigned to this worker')
    EVIDENCE.mkdir(exist_ok=True)
    receipt_file = EVIDENCE / (name + '.receipt.json')
    if receipt_file.exists():
        raise FileExistsError(receipt_file)
    receipt = {'url': address, 'method': 'GET', 'retrieved_utc': datetime.now(timezone.utc).isoformat(), 'user_agent': AGENT}
    request = Request(address, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'})
    opener = build_opener(NoRedirect())
    try:
        response = opener.open(request, timeout=14)
    except HTTPError as error:
        response = error
    except (URLError, TimeoutError) as error:
        receipt['error'] = str(error)
        receipt_file.write_text(json.dumps(receipt, indent=2) + '\n')
        print(name, receipt['error'])
        return
    with response:
        receipt.update(status=response.status, content_type=response.headers.get('Content-Type'), location=response.headers.get('Location'))
        try:
            body = response.read(LIMIT + 1)
        except (OSError, TimeoutError) as error:
            receipt['error'] = str(error)
        else:
            if len(body) > LIMIT:
                receipt['error'] = 'Body exceeded the evidence limit and was not retained'
            else:
                receipt.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
                matches = CREDENTIAL.findall(body)
                if matches:
                    quarantine = EVIDENCE.parent / 'quarantine'
                    quarantine.mkdir(exist_ok=True, mode=0o700)
                    quarantine_file = quarantine / name
                    quarantine_file.touch(mode=0o600, exist_ok=False)
                    quarantine_file.write_bytes(body)
                    receipt['quarantined_pattern_count'] = len(matches)
                else:
                    (EVIDENCE / name).write_bytes(body)
    receipt_file.write_text(json.dumps(receipt, indent=2) + '\n')
    print(name, receipt.get('status'), receipt.get('bytes'), receipt.get('error'), receipt.get('location'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('url')
    arguments = parser.parse_args()
    capture(arguments.name, arguments.url)
