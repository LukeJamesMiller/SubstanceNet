#!/usr/bin/env python3
"""Probe two distinct FCC routes without starting a large transfer."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import signal
import urllib.error
import urllib.request

USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
REQUEST_LIMIT = 30
ERROR_BODY_LIMIT = 16_384
RANGE_LAST = 511
HEADERS = ('Accept-Ranges', 'Content-Range', 'Content-Length', 'Content-Type',
           'Content-Encoding', 'ETag', 'Last-Modified', 'Retry-After')
STRONG_ETAG = re.compile(r'"[\x21\x23-\x7e\x80-\xff]*"\Z')
RANGE_SHAPE = re.compile(r'bytes (\d+)-(\d+)/(\d+)\Z')
ROUTES = {
    'transition-dec2017': ('https://transition.fcc.gov/form477/BroadbandData/Fixed/Dec17/Version%202/US-Fixed-with-Satellite-Dec2017.zip', 'HEAD'),
    'socrata-jun2018': ('https://opendata.fcc.gov/api/v3/views/ehbi-rr4z/export.csv?accessType=DOWNLOAD', 'GET'),
}
EVIDENCE = Path('route-evidence')


class DoNotRedirect(urllib.request.HTTPRedirectHandler):
    """Do not follow redirects whose access conditions are not established."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def deadline_exceeded(signum, frame):
    """Keep a header or body stall inside the probe budget."""
    raise TimeoutError('probe deadline exceeded')


def utc_now():
    """Return the UTC timestamp for the receipt."""
    return datetime.now(timezone.utc).isoformat()


def save_body(path, response, length, receipt):
    """Save only small evidence bodies to private storage."""
    body = response.read(length + 1)
    if len(body) > length:
        receipt['body'] = 'above evidence cap; not saved'
        return
    if body:
        path.write_bytes(body)
        receipt.update(body=path.name, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())


def probe(route_name):
    """Check one route, refusing full bodies and requiring a strong range validator."""
    address, method = ROUTES[route_name]
    EVIDENCE.mkdir(exist_ok=True)
    path = EVIDENCE / f'{route_name}.json'
    if path.exists():
        raise RuntimeError(f'Refusing unchanged retry: {path}')
    headers = {'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'}
    if method == 'GET':
        headers['Range'] = f'bytes=0-{RANGE_LAST}'
        headers['Accept'] = 'text/csv'
    receipt = {'address': address, 'method': method, 'request_headers': headers,
               'started_at_utc': utc_now()}
    request = urllib.request.Request(address, method=method, headers=headers)
    opener = urllib.request.build_opener(DoNotRedirect())
    signal.signal(signal.SIGALRM, deadline_exceeded)
    signal.alarm(REQUEST_LIMIT)
    try:
        try:
            response = opener.open(request, timeout=REQUEST_LIMIT)
        except urllib.error.HTTPError as response_error:
            response = response_error
        with response:
            receipt['http_status'] = response.code
            receipt['response_headers'] = {key: response.headers[key] for key in HEADERS if key in response.headers}
            response_headers = receipt['response_headers']
            if method == 'HEAD':
                receipt['result'] = 'archive header lead only; no archive bytes requested'
            elif response.code >= 400:
                receipt['result'] = 'HTTP error; not a range result'
                save_body(path.with_suffix('.private-body'), response, ERROR_BODY_LIMIT, receipt)
            elif response.code != 206:
                receipt['result'] = 'no HTTP 206; stopped at headers without reading an export body'
            else:
                match = RANGE_SHAPE.fullmatch(response_headers.get('Content-Range', ''))
                if (not match or tuple(map(int, match.groups()[:2])) != (0, RANGE_LAST)
                        or int(match.group(3)) <= RANGE_LAST):
                    receipt['result'] = 'no correctly bounded Content-Range; body not read'
                elif not STRONG_ETAG.fullmatch(response_headers.get('ETag', '')):
                    receipt['result'] = 'no strong ETag; body not read'
                elif response_headers.get('Content-Encoding', 'identity') != 'identity':
                    receipt['result'] = 'unexpected encoding; body not read'
                else:
                    save_body(path.with_suffix('.private-body'), response, RANGE_LAST + 1, receipt)
                    if receipt.get('bytes') == RANGE_LAST + 1:
                        receipt['result'] = 'first range valid; test a conditional disjoint range before attempting resume'
                    else:
                        receipt['result'] = 'received body length did not match requested range'
    except OSError as error:
        receipt['result'] = f'{type(error).__name__}: {error}'
    finally:
        signal.alarm(0)
        receipt['ended_at_utc'] = utc_now()
        path.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(f'{path}: HTTP {receipt.get("http_status", "not available")}; {receipt["result"]}')


def main():
    """Accept only fixed, separately reviewed route names."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('route', choices=ROUTES)
    probe(parser.parse_args().route)


if __name__ == '__main__':
    main()
