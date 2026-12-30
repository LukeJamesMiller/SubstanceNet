"""Try HUD's dated ZIP-to-county API with a national selector instead of a sample ZIP."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
POLICY_DIRECTORY = ROOT / 'access_test/row_04'
sys.path.insert(0, str(POLICY_DIRECTORY))
from probe_hud_api import (DoNotRedirect, ENDPOINT, EVIDENCE, HEADERS, RATIO_COLUMNS,
                           SENSITIVE, TOKEN_VARIABLE, respect_robots, verify_policy_inspections)

BODY_LIMIT = 64_000_000
TIMEOUT_SECONDS = 120
SELECTOR = 'All'
NOTICE_HEADERS = ('X-RateLimit-Limit', 'X-RateLimit-Remaining', 'Retry-After')


def inspect_quarter(year, quarter, destination):
    """Save one byte-exact reply and a credential-free receipt, independently of validation."""
    parameters = dict(type='2', query=SELECTOR, year=str(year), quarter=str(quarter))
    address = ENDPOINT + '?' + urlencode(parameters)
    verify_policy_inspections()
    respect_robots(EVIDENCE, address)
    credential = os.environ[TOKEN_VARIABLE]
    if not credential or any(character.isspace() for character in credential):
        raise ValueError('HUD credential missing or malformed')
    destination.mkdir(parents=True, exist_ok=False)
    request = Request(address, headers={**HEADERS, 'Accept': 'application/json'})
    request.add_unredirected_header('Authorization', 'Bearer ' + credential)
    try:
        response = build_opener(DoNotRedirect()).open(request, timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        response = error
    with response:
        body = response.read(BODY_LIMIT + 1)
        if len(body) > BODY_LIMIT or response.geturl() != address:
            raise ValueError('Unexpected response length or redirect')
        if response.headers.get('Content-Length') not in (None, str(len(body))):
            raise ValueError('Truncated reply')
        receipt = dict(address=address, method='GET', utc=datetime.now(timezone.utc).isoformat(),
                       status=response.status, size=len(body), sha256=hashlib.sha256(body).hexdigest(),
                       notices={name: response.headers[name] for name in NOTICE_HEADERS if name in response.headers})
    encoded = (json.dumps(receipt, indent=2) + '\n').encode()
    for content in (body, encoded):
        if credential.encode() in content or SENSITIVE.search(content):
            raise ValueError('Sensitive reply withheld')
    (destination / 'response').write_bytes(body)
    (destination / 'receipt.json').write_bytes(encoded)
    print(receipt['status'], len(body), 'bytes')
    if receipt['status'] != 200:
        raise ValueError('No HTTP 200 data response; stop without retry')
    notices = receipt['notices']
    if 'Retry-After' in notices or int(notices.get('X-RateLimit-Remaining', '0')) <= 3:
        raise RuntimeError('Pause for HUD rate limit; review the saved receipt before resuming')
    return validate_quarter(body, year, quarter)


def validate_quarter(body, year, quarter):
    """Validate national query identity without padding noncounty identifiers."""
    data = json.loads(body)['data']
    # HUD returns quarter as a JSON integer or a decimal string. Leave the body unchanged.
    assert str(data['quarter']) == str(quarter)
    assert (data['year'], data['crosswalk_type']) == (str(year), 'zip-county')
    assert data['input'].casefold() == SELECTOR.casefold()
    zip_codes = set()
    for record in data['results']:
        assert isinstance(record['zip'], str) and len(record['zip']) == 5 and record['zip'].isdigit()
        geoid = record['geoid']
        assert isinstance(geoid, str) and geoid.isdigit()
        assert len(geoid) == 5 or geoid in {'60', '64', '68', '70'}, 'Inspect unexpected native geoid'
        assert set(RATIO_COLUMNS).issubset(record)
        zip_codes.add(record['zip'])
    assert len(zip_codes) > 1, 'No multi-ZIP result'
    print(len(data['results']), 'relationships;', len(zip_codes), 'distinct ZIP codes')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('year', type=int)
    parser.add_argument('quarter', type=int, choices=range(1, 5))
    parser.add_argument('destination', type=Path)
    arguments = parser.parse_args()
    inspect_quarter(arguments.year, arguments.quarter, arguments.destination)
