"""Capture bounded documentation responses, with explicit redirect and robots checks."""
import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import urllib.robotparser

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.jsonl'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
TIMEOUT = 12
SECRET = re.compile(rb'sk\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+')


class NoRedirect(HTTPRedirectHandler):
    """Keep every redirect visible for separate host and path review."""

    def redirect_request(self, *args, **kwargs):
        """Do not issue a second request implicitly."""
        return None


def probe(label, address, method):
    """Check existing robots evidence and record one official request."""
    parsed = urlsplit(address)
    assert parsed.scheme == 'https' and not parsed.username and not parsed.password
    robots_address = f'https://{parsed.netloc}/robots.txt'
    records = [json.loads(line) for line in LOG.read_text().splitlines()] if LOG.exists() else []
    if address != robots_address:
        robot_record = next(item for item in reversed(records) if item['url'] == robots_address)
        status = robot_record['status']
        assert status == 200 or 400 <= status < 500
        if status == 200:
            parser = urllib.robotparser.RobotFileParser()
            parser.parse((ROOT / robot_record['path']).read_text().splitlines())
            assert parser.can_fetch(AGENT, address), f'Robots disallows {address}'
            rate = parser.request_rate(AGENT)
            delay = parser.crawl_delay(AGENT) or 1
            if rate:
                delay = max(delay, rate.seconds)
            time.sleep(delay)
    assert not any(item['label'] == label for item in records)
    event = {'label': label, 'method': method, 'url': address,
             'time_utc': datetime.now(timezone.utc).isoformat(), 'status': None}
    try:
        try:
            response = build_opener(NoRedirect()).open(Request(address, headers={'User-Agent': AGENT}, method=method), timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            event['status'] = response.code
            event['headers'] = {key: response.headers[key] for key in ('Content-Type', 'Content-Length', 'Last-Modified', 'Location', 'Retry-After') if key in response.headers and not SECRET.search(response.headers[key].encode())}
            body = response.read(LIMIT + 1) if method == 'GET' else b''
            assert len(body) <= LIMIT, 'Bounded reader stopped: body exceeds cap'
            event['bytes'] = len(body)
            event['sha256'] = hashlib.sha256(body).hexdigest()
            if SECRET.search(body):
                raise ValueError('Incidental credential pattern; response not saved')
            if method == 'GET':
                path = ROOT / (label + '.body')
                path.write_bytes(body)
                event['path'] = path.name
    except (URLError, TimeoutError, AssertionError, ValueError) as error:
        event['error'] = str(error)
    with LOG.open('a') as logfile:
        logfile.write(json.dumps(event) + '\n')
    print(label, event['status'], event.get('bytes'), event.get('error', ''))


if __name__ == '__main__':
    probe(*sys.argv[1:])
