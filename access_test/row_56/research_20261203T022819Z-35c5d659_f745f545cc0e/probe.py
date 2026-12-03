"""Make finite, provenance-recorded requests for the LEHD Origin-Destination Employment Statistics access test."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent
POLICY_ROOT = ROOT.parents[1] / 'row_04' / 'evidence'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
TIMEOUT_SECONDS = 12
REQUEST_INTERVAL = 2.0
ROBOTS = {'www.census.gov': 'census-robots.txt', 'www2.census.gov': 'files-robots.txt'}
LEHD_HOST = 'lehd.ces.census.gov'
ROBOTS_ADDRESS = f'https://{LEHD_HOST}/robots.txt'
RECEIPT_HEADERS = ('Content-Length', 'Content-Type', 'Last-Modified', 'Location',
                   'Retry-After', 'ETag', 'Content-Encoding', 'Accept-Ranges')
SECRET = re.compile(rb'\bsk\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|(?:AKIA|ASIA)[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,}|(?i:x-amz-signature|x-goog-signature)=[0-9a-fA-F]{20,}')


class NoRedirect(HTTPRedirectHandler):
    """Require explicit, robots-checked follow-up of a redirect."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Keep redirects as recorded HTTP results."""
        return None


def fetch(method, label, address):
    """Save exact response bytes and preserve an HTTP receipt for each request."""
    parsed = urlsplit(address)
    assert parsed.scheme == 'https' and parsed.hostname in {*ROBOTS, LEHD_HOST} and not parsed.query
    interval = REQUEST_INTERVAL
    if address != ROBOTS_ADDRESS:
        policy = RobotFileParser()
        if parsed.hostname == LEHD_HOST:
            robots_receipt = json.loads((ROOT / 'evidence' / 'lehd-robots.json').read_text())
            status = robots_receipt.get('status')
            assert status is not None and not robots_receipt.get('error')
            if status == 200:
                policy.parse((ROOT / 'evidence' / robots_receipt['saved']).read_text().splitlines())
            else:
                assert 400 <= status <= 499, 'Resolve robots outcome before accessing LEHD host'
                policy.parse([])
        else:
            policy.parse((POLICY_ROOT / ROBOTS[parsed.hostname]).read_text().splitlines())
        assert policy.can_fetch('SubstanceNet-collector', address), address
        interval = max(interval, policy.crawl_delay('SubstanceNet-collector') or 0)
        request_rate = policy.request_rate('SubstanceNet-collector')
        if request_rate:
            interval = max(interval, request_rate.seconds / request_rate.requests)
        # Honor the host delay even across separate invocations.
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        for prior_path in (ROOT / 'evidence').glob('*.json'):
            prior = json.loads(prior_path.read_text())
            if urlsplit(prior['address']).hostname == parsed.hostname:
                elapsed = (now_utc - datetime.datetime.fromisoformat(prior['utc'])).total_seconds()
                if elapsed < interval:
                    time.sleep(interval - elapsed)
    receipt_path = ROOT / 'evidence' / f'{label}.json'
    assert not receipt_path.exists(), receipt_path
    receipt = {'method': method, 'address': address, 'user_agent': USER_AGENT,
               'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    opener = build_opener(NoRedirect())
    request = Request(address, method=method, headers={'User-Agent': USER_AGENT,
                                                       'Accept-Encoding': 'identity'})
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT_SECONDS)
        except HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.code
            receipt['headers'] = {}
            for header_name in RECEIPT_HEADERS:
                value = response.headers.get(header_name)
                if value is not None:
                    if SECRET.search(value.encode()) or (header_name == 'Location' and '?' in value):
                        receipt['headers'][header_name] = '[withheld: query or credential pattern]'
                    else:
                        receipt['headers'][header_name] = value
            if method != 'HEAD':
                length = response.headers.get('Content-Length')
                if length and length.isdecimal() and int(length) > MAX_BYTES:
                    raise ValueError('Advertised body above 10 MB; no body read')
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise ValueError('Body above 10 MB; no body saved')
                matches = len(SECRET.findall(body))
                if matches:
                    raise ValueError(f'No body saved: {matches} credential-pattern matches')
                body_path = ROOT / 'evidence' / f'{label}.response'
                body_path.write_bytes(body)
                receipt.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                               saved=body_path.name)
    except (ValueError, URLError, OSError) as error:
        receipt['error'] = str(error)
    finally:
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(label, receipt.get('status'), receipt.get('headers'), receipt.get('bytes'), receipt.get('error'), flush=True)
    time.sleep(interval)


if __name__ == '__main__':
    # Accept only complete triples, so labels unambiguously identify individual responses.
    arguments = sys.argv[1:]
    assert arguments and len(arguments) % 3 == 0
    for position in range(0, len(arguments), 3):
        fetch(*arguments[position:position + 3])
