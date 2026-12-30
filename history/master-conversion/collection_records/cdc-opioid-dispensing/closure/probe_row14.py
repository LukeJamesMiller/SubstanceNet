"""Inspect distinct predecessor candidates on the approved CDC Archives route."""
from datetime import datetime, UTC
from hashlib import sha256
from pathlib import Path
import json
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, Request

BASE = 'https://archive.cdc.gov/www_cdc_gov/'
LIMIT = 1_000_000
REQUESTS = {
    'county2016.html': ('drugoverdose/rxrate-maps/county2016.html', 'Original table and dates; prior request was HEAD only.'),
    'county2015.html': ('drugoverdose/rxrate-maps/county2015.html', 'Original table and dates from the official sitemap.'),
    'county2014.html': ('drugoverdose/rxrate-maps/county2014.html', 'Original table and dates from the official sitemap.'),
    '2017-cdc-announcement.html': ('media/releases/2017/p0706-opioid.html', 'Dated CDC announcement of national county-level prescribing analysis.'),
    '2016-cdc-announcement.html': ('media/releases/2016/p1216-continuing-opioid-epidemic.html', 'Check CDC late-2016 announcement for contemporaneous county dispensing release.'),
}


class NoRedirect(HTTPRedirectHandler):
    """Keep redirects visible and stay on the authorized host and path."""
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def inspect(filename):
    """Save request provenance and unchanged HTML after a credential-pattern scan."""
    relative_url, reason = REQUESTS[filename]
    address = BASE + relative_url
    retrieved = datetime.now(UTC).isoformat()
    receipt = {'url': address, 'method': 'GET', 'started_utc': retrieved, 'reason': reason}
    request = Request(address, headers={'User-Agent': 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'})
    try:
        with build_opener(NoRedirect()).open(request, timeout=10) as response:
            body = response.read(LIMIT + 1)
            receipt.update(status=response.status, content_type=response.headers.get('Content-Type'), bytes=len(body), sha256=sha256(body).hexdigest())
            if len(body) > LIMIT:
                receipt['error'] = 'Response exceeds probe cap; only prefix hashed.'
            elif re.search(rb'sk\.eyJ[A-Za-z0-9_.-]+|gh[pousr]_[A-Za-z0-9]{30,}|AIza[A-Za-z0-9_-]{35}|AKIA[A-Z0-9]{16}', body):
                receipt['error'] = 'Incidental credential pattern; body not written.'
            else:
                Path(filename).write_bytes(body)
    except HTTPError as error:
        receipt.update(status=error.code, error=error.reason)
    except (URLError, TimeoutError) as error:
        receipt['error'] = str(error)
    receipt['completed_utc'] = datetime.now(UTC).isoformat()
    Path(f'{filename}.probe.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt), flush=True)


if __name__ == '__main__':
    for filename in REQUESTS:
        if Path(f'{filename}.probe.json').exists():
            continue
        time.sleep(4)
        inspect(filename)
