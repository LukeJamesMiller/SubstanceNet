"""Check the Wayback capture index for pre-2017 legacy CDC county-map URLs."""
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser

from probe_row14 import NoRedirect

HOST = 'https://web.archive.org'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 250_000
TARGETS = {'legacy-index': 'www.cdc.gov/drugoverdose/rxrate-maps/*', 'older-index': 'www.cdc.gov/drugoverdose/maps/rxrate-maps*'}


def fetch(label, address):
    """Keep a bounded response and receipt or an explicit access failure."""
    receipt_path = Path(label + '.probe.json')
    assert not receipt_path.exists(), 'Do not repeat an unchanged request.'
    receipt = {'url': address, 'method': 'GET', 'started_utc': datetime.now(UTC).isoformat()}
    body = None
    try:
        request = Request(address, headers={'User-Agent': AGENT})
        with build_opener(NoRedirect()).open(request, timeout=9) as response:
            content = response.read(LIMIT + 1)
            receipt.update(status=response.status, content_type=response.headers.get('Content-Type'), bytes=len(content))
            if len(content) <= LIMIT and not re.search(rb'sk\.eyJ[A-Za-z0-9_.-]+|gh[pousr]_[A-Za-z0-9]{30,}|AIza[A-Za-z0-9_-]{35}', content):
                receipt['sha256'] = sha256(content).hexdigest()
                body = content
                Path(label + '.body').write_bytes(body)
            else:
                receipt['error'] = 'Body exceeded cap or credential scan failed.'
    except HTTPError as error:
        receipt.update(status=error.code, error=error.reason)
    except (URLError, TimeoutError) as error:
        receipt['error'] = str(error)
    receipt['completed_utc'] = datetime.now(UTC).isoformat()
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)
    return body


if __name__ == '__main__':
    robots_receipt = Path('wayback-robots.probe.json')
    if not robots_receipt.exists():
        fetch('wayback-robots', HOST + '/robots.txt')
    status = json.loads(robots_receipt.read_text()).get('status', 0)
    robots_body = Path('wayback-robots.body')
    policy = RobotFileParser()
    if robots_body.exists():
        policy.parse(robots_body.read_text().splitlines())
    elif 400 <= status < 500:
        policy.parse(['User-agent: *', 'Disallow:'])
        print(f'Robots HTTP {status}: no robots rule under Q-002.')
    else:
        raise SystemExit('No usable robots reply under Q-002; CDX not attempted.')
    for label, target in TARGETS.items():
        query = urlencode({'url': target, 'to': '20161231', 'output': 'json', 'filter': 'statuscode:200', 'limit': 30})
        address = HOST + '/cdx/search/cdx?' + query
        if policy.can_fetch(AGENT, address):
            time.sleep(max(4, policy.crawl_delay(AGENT) or 0))
            fetch('wayback-' + label, address)
        else:
            print(f'{label}: CDX path disallowed by saved robots.txt; not requested.')
