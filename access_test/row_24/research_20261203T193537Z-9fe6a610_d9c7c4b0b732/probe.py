"""Save bounded CDC AtlasPlus access evidence, never following redirects implicitly."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / 'evidence'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
TIMEOUT = 18
DELAY = 1.1
TOKEN_PATTERN = re.compile(rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{8,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}', re.I)


class PreserveRedirect(urllib.request.HTTPRedirectHandler):
    """Make the redirect a recorded response rather than a new request."""
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


OPENER = urllib.request.build_opener(PreserveRedirect)


TABLE_API = "https://gis.cdc.gov/api/AtlasPlus/qtOutputData"
TABLE_PAGE = "https://gis.cdc.gov/grasp/nchhstpatlas/tables.html"

REQUESTS = {
    "hiv-table": ("POST", TABLE_API),
    "hcv-table": ("POST", TABLE_API),
    "table-script": ("GET", "https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/2.bundle.js"),
    "table-choices": ("GET", "https://gis.cdc.gov/api/AtlasPlus/getInitData/00"),
}


VARIABLE_IDS = {
    "hiv-table": "203,5266,545,650,551,601,801",
    "hcv-table": "212,5005,545,651,551,601,801",
}


def capture(label):
    """Record status, provenance and an unmodified body when safe and bounded."""
    method, address = REQUESTS[label]
    if (EVIDENCE / f'{label}.json').exists():
        raise ValueError(f'Already requested: {label}')
    headers = {'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'}
    payload = None
    if label in VARIABLE_IDS:
        headers.update({'Content-Type': 'application/json; charset=utf-8', 'Referer': TABLE_PAGE,
                        'Origin': 'https://gis.cdc.gov', 'X-Requested-With': 'XMLHttpRequest',
                        'Accept': 'application/json, text/javascript, */*; q=0.01'})
        payload = json.dumps({'VariableIDs': VARIABLE_IDS[label]}, separators=(',', ':')).encode('ascii')
    request = urllib.request.Request(address, data=payload, method=method, headers=headers)
    metadata = {'address': address, 'method': method, 'user_agent': USER_AGENT, 'utc': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    if payload is not None:
        metadata["request_body"] = payload.decode("ascii")
    try:
        try:
            response = OPENER.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            metadata.update(status=response.status, content_type=response.headers.get('Content-Type'), content_length=response.headers.get('Content-Length'))
            location = response.headers.get('Location')
            if location and not urllib.parse.urlparse(location).query and not TOKEN_PATTERN.search(location.encode()):
                metadata['location'] = location
            if method != 'HEAD':
                body = response.read(MAX_BYTES + 1)
                metadata['bytes'] = len(body)
                if len(body) > MAX_BYTES:
                    metadata['error'] = 'Read limit exceeded; body not saved.'
                elif TOKEN_PATTERN.search(body):
                    metadata['error'] = 'Potential incidental credentials detected; body not saved.'
                else:
                    metadata['sha256'] = hashlib.sha256(body).hexdigest()
                    metadata['body'] = f'{label}.body'
                    (EVIDENCE / metadata['body']).write_bytes(body)
    except (OSError, ValueError) as error:
        metadata['error'] = f'{type(error).__name__}: {error}'
    (EVIDENCE / f'{label}.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(label, metadata.get('status'), metadata.get('bytes'), metadata.get('error', ''), flush=True)
    time.sleep(DELAY)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels', nargs='+', choices=REQUESTS)
    arguments = parser.parse_args()
    for label in arguments.labels:
        capture(label)
