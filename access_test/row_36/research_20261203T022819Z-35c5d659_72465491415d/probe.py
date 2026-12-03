"""Capture bounded, identifiable official BEA access-test evidence."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
MAX_BYTES = 10_000_000
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
APPROVED_HOSTS = {'www.bea.gov', 'apps.bea.gov', 'api.bea.gov'}
SECRET_PATTERN = re.compile(rb'\b(?:[ps]k|tk)\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{10,}')
FORM_PATHS = {'/iTable/core/data/app/GetSteps', '/iTable/core/data/app/GetStep'}
TIMEOUT = 20
QUERY_NAMES = {'ReqID', 'step', 'v271', 'field_related_product_target_id', 'created_1', 'title', 'page'}


class NoRedirect(HTTPRedirectHandler):
    """Log a redirect before making any new request."""

    def redirect_request(self, request, response, status, message, headers, target):
        """Reject automatic redirect traversal."""
        return None


def capture(method, name, address, payload=None):
    """Read one verified path and record the observed outcome."""
    parts = urlsplit(address)
    assert parts.scheme == 'https' and parts.netloc in APPROVED_HOSTS
    assert all(key in QUERY_NAMES for key, value in parse_qsl(parts.query))
    assert re.fullmatch(r'[A-Za-z0-9_.-]+', name)
    response_path = EVIDENCE / name
    request_path = EVIDENCE / f'{name}.json'
    assert not request_path.exists() and not response_path.exists()
    result = {
        'address': address,
        'utc': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'method': method,
        'user_agent': USER_AGENT,
    }
    headers = {'User-Agent': USER_AGENT}
    body_bytes = None
    if method == 'POST':
        assert parts.netloc == 'apps.bea.gov' and parts.path in FORM_PATHS
        assert isinstance(payload, dict) and payload['appid'] == 70
        body_bytes = json.dumps(payload, separators=(',', ':')).encode()
        assert not SECRET_PATTERN.search(body_bytes)
        result['request_body'] = body_bytes.decode()
        headers['Content-Type'] = 'application/json'
    request = Request(address, headers=headers, method=method, data=body_bytes)
    opener = build_opener(NoRedirect)
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            result['status'] = response.status
            for field in ('Content-Length', 'Content-Type', 'Last-Modified', 'Location', 'Retry-After'):
                value = response.headers.get(field)
                if value and not SECRET_PATTERN.search(value.encode()):
                    result[field.lower()] = value
            if method != 'HEAD':
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    result['error'] = 'Body crossed the 10 MB limit; not saved.'
                elif SECRET_PATTERN.search(body):
                    result['error'] = 'Credential pattern matched; body not saved or printed.'
                else:
                    response_path.write_bytes(body)
                    result['saved'] = name
                    result['bytes'] = len(body)
                    result['sha256'] = hashlib.sha256(body).hexdigest()
    except (URLError, TimeoutError) as error:
        result['error'] = type(error).__name__
    request_path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('method', choices=('GET', 'HEAD', 'POST'))
    parser.add_argument('name')
    parser.add_argument('address')
    parser.add_argument('--payload', type=json.loads)
    arguments = parser.parse_args()
    capture(arguments.method, arguments.name, arguments.address, arguments.payload)
