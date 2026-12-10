#!/usr/bin/env python3
"""Fetch HRSA archive evidence with scoped receipts and fail-closed robots checks."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import time
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
WORKSPACE = Path(__file__).resolve().parent
RECEIPTS = WORKSPACE / 'receipts'
QUARANTINE = WORKSPACE / 'private_quarantine'
TIMEOUT = 9
METADATA_CAP = 4 * 1024 * 1024
MAX_PAYLOAD = 256 * 1024 * 1024
CHUNK_SIZE = 128 * 1024
HTTP_OK = 200
LEGACY_HOSTS = {'data.hrsa.gov', 'datawarehouse.hrsa.gov', 'www.hrsa.gov'}
INITIAL_POLICIES = {
    'doi': 'https://doi.org/robots.txt',
    'harvard': 'https://dataverse.harvard.edu/robots.txt',
    'icpsr': 'https://www.icpsr.umich.edu/robots.txt',
    'wayback': 'https://web.archive.org/robots.txt',
    'archive': 'https://archive.org/robots.txt',
}


class NoRedirect(HTTPRedirectHandler):
    """Record redirects without sending an unchecked request."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        """Prevent the standard library from following the redirect."""
        return None


OPENER = build_opener(NoRedirect())


def write_receipt(name, receipt):
    """Keep response metadata private until the coordinator reviews it."""
    path = RECEIPTS / f'{name}.json'
    path.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')


def robots_check(address, policy_name):
    """Apply Q-002 to the robots response for this exact origin."""
    evidence = json.loads((RECEIPTS / f'{policy_name}.json').read_text())
    parts = urlsplit(address)
    expected = urlunsplit((parts.scheme, parts.netloc, '/robots.txt', '', ''))
    if evidence['url'] != expected:
        return False, 'Robots record is for another origin'
    for _redirect_hop in range(5):
        status = evidence.get('http_status')
        if status not in (301, 302, 303, 307, 308):
            break
        target = evidence.get('headers', {}).get('Location')
        redirected = None
        for candidate in RECEIPTS.glob('robots-*.json'):
            item = json.loads(candidate.read_text())
            if item['url'] == target:
                redirected = item
                break
        if redirected is None:
            return False, 'Robots redirect target not yet retrieved'
        evidence = redirected
    status = evidence.get('http_status')
    if status is not None and 400 <= status < 500:
        return True, 'Q-002: 4xx sets no rule'
    if status is None or not 200 <= status < 300 or not evidence.get('complete'):
        return False, 'No usable robots reply; do not request this origin yet'
    robots = RobotFileParser()
    raw_policy = (WORKSPACE / evidence['body']).read_text(errors='replace')
    robots.parse(raw_policy.splitlines())
    delay = max(1, robots.crawl_delay(USER_AGENT) or 0)
    rate = robots.request_rate(USER_AGENT)
    if rate and rate.requests:
        delay = max(delay, rate.seconds / rate.requests)
    time.sleep(delay)
    if not robots.can_fetch(USER_AGENT, address):
        return False, 'Disallowed by saved robots rules'
    return True, 'Allowed by saved robots rules'


def fetch(name, address, policy_name=None, terms_names=(), payload=False, method='GET'):
    """Save exact bytes and a receipt, with no retries or implicit redirects."""
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', name):
        raise ValueError('Invalid receipt name')
    if (RECEIPTS / f'{name}.json').exists():
        raise ValueError('Existing receipt; do not repeat unchanged requests')
    parts = urlsplit(address)
    if parts.scheme != 'https' or not parts.hostname or parts.username or parts.password:
        raise ValueError('Expected an unauthenticated HTTPS endpoint')
    receipt = {'url': address, 'method': method, 'robots_receipt': policy_name,
               'terms_receipts': list(terms_names), 'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    if parts.path != '/robots.txt':
        if not policy_name:
            raise ValueError('Non-robots requests require an origin policy receipt')
        permitted, reason = robots_check(address, policy_name)
        receipt['robots_decision'] = reason
        if not permitted:
            receipt['outcome'] = 'not sent'
            write_receipt(name, receipt)
            return
    if payload:
        if not terms_names:
            raise ValueError('Payload retrieval needs reviewed reuse evidence')
        for terms_name in terms_names:
            terms = json.loads((RECEIPTS / f'{terms_name}.json').read_text())
            if terms.get('http_status') != HTTP_OK or not terms.get('complete'):
                raise ValueError('Cannot rely on an unread terms page')
    output_path = QUARANTINE / f'{name}.body'
    maximum = MAX_PAYLOAD if payload else METADATA_CAP
    digest = hashlib.sha256()
    count = 0
    receipt['requested_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    try:
        try:
            response = OPENER.open(Request(address, headers={'User-Agent': USER_AGENT,
                                                           'Accept-Encoding': 'identity'}, method=method), timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response, output_path.open('xb') as output:
            receipt['http_status'] = response.code
            selected_headers = ('Content-Length', 'Content-Type', 'Content-Encoding', 'Content-Disposition',
                                'Location', 'Memento-Datetime', 'X-Archive-Orig-Content-Length',
                                'X-Archive-Orig-Content-Type', 'Last-Modified', 'Retry-After', 'X-Mitmproxy-Blocked-Reason')
            receipt['headers'] = {header: response.headers[header] for header in selected_headers
                                  if header in response.headers}
            for chunk in iter(lambda: response.read(CHUNK_SIZE), b''):
                if count + len(chunk) > maximum:
                    raise ValueError('Response exceeded byte ceiling; only a partial body was saved')
                output.write(chunk)
                digest.update(chunk)
                count += len(chunk)
        length = receipt['headers'].get('Content-Length')
        if method == 'GET' and length is not None and int(length) != count:
            raise ValueError('Response byte count does not match Content-Length')
        receipt['complete'] = True
    except (HTTPException, URLError, OSError, ValueError) as error:
        receipt['error'] = f'{type(error).__name__}: {error}'
        receipt['complete'] = False
    finally:
        if output_path.exists():
            receipt.update(body=str(output_path.relative_to(WORKSPACE)), bytes=count, sha256=digest.hexdigest())
        receipt['finished_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        write_receipt(name, receipt)


def main():
    """Run the fixed initial policy probe or one explicitly reviewed request."""
    os.umask(0o077)
    RECEIPTS.mkdir(exist_ok=True)
    QUARANTINE.mkdir(exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest='command', required=True)
    subcommands.add_parser('policies')
    request = subcommands.add_parser('request')
    request.add_argument('name')
    request.add_argument('url')
    request.add_argument('--robots')
    request.add_argument('--terms', nargs='*', default=[])
    request.add_argument('--payload', action='store_true')
    request.add_argument('--head', action='store_true')
    arguments = parser.parse_args()
    if arguments.command == 'policies':
        for name, url in INITIAL_POLICIES.items():
            fetch(f'robots-{name}', url)
    else:
        fetch(arguments.name, arguments.url, arguments.robots, arguments.terms, arguments.payload, 'HEAD' if arguments.head else 'GET')


if __name__ == '__main__':
    main()
