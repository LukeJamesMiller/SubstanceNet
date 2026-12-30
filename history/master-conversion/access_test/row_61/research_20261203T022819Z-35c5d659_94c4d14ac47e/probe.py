"""Capture small official NOAA access-test responses and request receipts."""

import datetime
import hashlib
import http.client
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser


DIRECTORY = pathlib.Path(__file__).resolve().parent
EVIDENCE = DIRECTORY / 'evidence'
RECEIPTS = EVIDENCE / 'requests.json'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
MIN_DELAY = 2
TIMEOUT = 18
REQUEST_LIMIT = 24
CREDENTIAL_PATTERN = re.compile(
    rb'(?:[sp]k\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{15,}|'
    rb'gh[pousr]_[A-Za-z0-9]{30,}|AKIA[A-Z0-9]{16}|'
    rb'X-Amz-(?:Signature|Credential)=[^\s"&]{5,})', re.I
)
HEADER_FIELDS = ('Content-Type', 'Content-Length', 'Last-Modified', 'ETag', 'Accept-Ranges', 'Location', 'Retry-After', 'X-RateLimit-Limit', 'Content-Range')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Require inspection of a redirect before sending another request."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Do not follow server-selected destinations automatically."""
        return None


def load_receipts():
    """Read the local request ledger, including unsuccessful attempts."""
    return json.loads(RECEIPTS.read_text()) if RECEIPTS.exists() else []


def robot_delay(url, receipts):
    """Verify the stored robots response and return its minimum spacing."""
    address = urllib.parse.urlsplit(url)
    robots_url = f'{address.scheme}://{address.netloc}/robots.txt'
    relevant = [receipt for receipt in receipts if receipt['url'] == robots_url]
    if not relevant:
        raise SystemExit(f'No robots evidence for {address.netloc}')
    receipt = relevant[-1]
    status = receipt.get('status')
    if status is not None and 400 <= status < 500:
        return MIN_DELAY
    if status is None or not 200 <= status < 300 or 'file' not in receipt:
        raise SystemExit(f'Robots result for {address.netloc} is unresolved: {status}')
    robots = urllib.robotparser.RobotFileParser()
    lines = (DIRECTORY / receipt['file']).read_text(errors='replace').splitlines()
    robots.parse(lines)
    # The observed files have one wildcard group. Check globbed exclusions
    # explicitly because some Python versions only match literal prefixes.
    target = address.path
    if address.query:
        target += '?' + address.query
    for line in lines:
        directive, separator, pattern = line.split('#', 1)[0].partition(':')
        pattern = pattern.strip()
        if separator and directive.lower() == 'disallow' and pattern:
            expression = re.escape(pattern.removesuffix('$')).replace(r'\*', '.*')
            if pattern.endswith('$'):
                expression += '$'
            if re.match(expression, target):
                raise SystemExit('Robots disallows this path; do not request it')
    agent = USER_AGENT.split()[0]
    if not robots.can_fetch(agent, url):
        raise SystemExit('Robots disallows this path')
    rate = robots.request_rate(agent)
    rate_delay = rate.seconds / rate.requests if rate else 0
    return max(MIN_DELAY, robots.crawl_delay(agent) or 0, rate_delay)


def probe(label, method, url, range_header=None):
    """Apply robots and spacing before sending one bounded official request."""
    receipts = load_receipts()
    if len(receipts) >= REQUEST_LIMIT:
        raise SystemExit('Source request cap reached')
    if any(receipt['label'] == label for receipt in receipts):
        raise SystemExit('Receipt label already exists')
    if CREDENTIAL_PATTERN.search(url.encode()):
        raise SystemExit('Possible credential in request address')
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or parsed.username or parsed.password:
        raise SystemExit('Unapproved URL form')
    delay = MIN_DELAY if parsed.path == '/robots.txt' else robot_delay(url, receipts)
    if receipts:
        time.sleep(delay)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    record = {'label': label, 'method': method, 'url': url, 'retrieval_utc': now}
    headers = {'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'}
    if range_header:
        headers['Range'] = range_header
        record['range'] = range_header
    request = urllib.request.Request(url, method=method, headers=headers)
    try:
        try:
            response = urllib.request.build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as response_error:
            response = response_error
        with response:
            record['status'] = response.status
            record['headers'] = {}
            for name in HEADER_FIELDS:
                value = response.headers.get(name)
                if value is not None:
                    record['headers'][name] = '[possible credential withheld]' if CREDENTIAL_PATTERN.search(value.encode()) else value
            if method != 'HEAD':
                length = response.headers.get('Content-Length')
                if range_header and response.status == 200:
                    raise ValueError('Range ignored; body not read')
                if length is not None and int(length) > LIMIT:
                    raise ValueError('Advertised body exceeds 10 MB; not read')
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    raise ValueError('Body exceeds 10 MB; not saved')
                matches = CREDENTIAL_PATTERN.findall(body)
                if matches:
                    raise ValueError(f'Possible credential matches in unsaved body: {len(matches)}')
                path = EVIDENCE / f'{label}.response'
                path.write_bytes(body)
                record.update(file=str(path.relative_to(DIRECTORY)), bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    except (OSError, ValueError, http.client.HTTPException) as error:
        record['error'] = str(error)
    finally:
        receipts.append(record)
        RECEIPTS.write_text(json.dumps(receipts, indent=2) + '\n')
    print(json.dumps(record))


if __name__ == '__main__':
    probe(*sys.argv[1:])
