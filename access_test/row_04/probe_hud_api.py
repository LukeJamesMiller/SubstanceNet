"""Test the approved HUD endpoint for one ZIP Code and one quarter. Never follow a redirect."""

import argparse
import hashlib
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, build_opener

from probe_hud_pages import (
    AGENT, BYTE_LIMIT, DoNotRedirect, HEADERS, HOST, SENSITIVE, TIMEOUT_SECONDS,
    TOKEN_VARIABLE, respect_robots,
)

DIRECTORY = Path(__file__).resolve().parent
EVIDENCE = DIRECTORY / 'evidence'
ENDPOINT = HOST + '/hudapi/public/usps'
PARAMETERS = {'type': '2', 'query': '02108', 'year': '2025', 'quarter': '4'}
ADDRESS = ENDPOINT + '?' + urlencode(PARAMETERS)
# The list path is a metadata lead, not an established release inventory.
REQUESTS = {'zip-county': ADDRESS, 'quarter-list': ENDPOINT + '/list'}
# Limit release checks to the same ZIP and relationship. Do not test national data.
FIRST_YEAR = 2017
LAST_YEAR = 2025
QUARTERS = ('1', '2', '3', '4')
RELEASES = [(str(FIRST_YEAR - 1), '4')]
for release_year in range(FIRST_YEAR, LAST_YEAR + 1):
    RELEASES.extend((str(release_year), quarter) for quarter in QUARTERS)
for year, quarter in RELEASES:
    release_parameters = {**PARAMETERS, 'year': year, 'quarter': quarter}
    release_address = ENDPOINT + '?' + urlencode(release_parameters)
    if release_address != ADDRESS:
        REQUESTS[f'{year}q{quarter}'] = release_address
MIN_SECONDS_BETWEEN_CALLS = 3
QUOTA_RESERVE = 2
FILE_PREFIX = 'q006-'
BODY_SUFFIX = '.txt'
METADATA_SUFFIX = '.json'
APPROVAL = 'Q-006'
QUARTER_LIST = 'quarter-list'
RATIO_COLUMNS = ('res_ratio', 'bus_ratio', 'oth_ratio', 'tot_ratio')
INSPECTIONS = {'q002-api-terms': HOST + '/portal/dataset/api-terms-of-service.html',
               'q002-api-guide': HOST + '/portal/dataset/uspszip-api.html'}
RESPONSE_HEADERS = ('Retry-After', 'RateLimit', 'RateLimit-Policy', 'RateLimit-Limit',
                    'RateLimit-Remaining', 'RateLimit-Reset', 'X-RateLimit-Limit',
                    'X-RateLimit-Remaining', 'X-RateLimit-Reset', 'Link', 'Attribution', 'License')


def verify_policy_inspections():
    """Check the documented gaps covered by the ruling. They are not readable terms."""
    for name, address in INSPECTIONS.items():
        body_path = EVIDENCE / (name + '.txt')
        metadata = json.loads((EVIDENCE / (name + '.txt.json')).read_bytes())
        assert metadata['method'] == 'GET' and metadata['address'] == address
        assert body_path.read_bytes() == b'' and metadata['status'] == 202
        assert metadata['sha256'] == hashlib.sha256(body_path.read_bytes()).hexdigest()


def check_quarter(body, address):
    """Confirm that HUD returned the requested period rather than a default period."""
    query = parse_qs(urlsplit(address).query)
    data = json.loads(body)['data']
    assert data['year'] == query['year'][0] and data['quarter'] == query['quarter'][0]
    assert data['input'] == PARAMETERS['query'] and data['crosswalk_type'] == 'zip-county'
    assert isinstance(data['results'], list) and data['results']
    for result in data['results']:
        assert result['zip'] == PARAMETERS['query'] and isinstance(result['geoid'], str)
        assert len(result['geoid']) == 5 and result['geoid'].isdigit()
        assert all(isinstance(result[column], (int, float)) for column in RATIO_COLUMNS)


def main():
    """Save the response bytes and public request facts, never the authorization value."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='New output directory for each inspection.')
    parser.add_argument('--resource', choices=REQUESTS, required=True)
    arguments = parser.parse_args()
    directory = arguments.directory
    address = REQUESTS[arguments.resource]
    directory.mkdir(parents=True, exist_ok=True)
    response_path = directory / (FILE_PREFIX + arguments.resource + BODY_SUFFIX)
    metadata_path = Path(str(response_path) + METADATA_SUFFIX)
    if response_path.exists() or metadata_path.exists():
        raise FileExistsError('Do not overwrite existing evidence.')
    time.sleep(MIN_SECONDS_BETWEEN_CALLS)
    verify_policy_inspections()
    respect_robots(EVIDENCE, address)
    token = os.environ[TOKEN_VARIABLE]
    if not token or any(character.isspace() for character in token):
        raise ValueError('The required environment credential is empty or malformed.')
    request = Request(address, headers={**HEADERS, 'Accept': 'application/json'})
    request.add_unredirected_header('Authorization', 'Bearer ' + token)
    try:
        response = build_opener(DoNotRedirect()).open(request, timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        # HTTP errors are reported as replies, not mistaken for data.
        response = error
    except (URLError, OSError, ValueError):
        # A transport exception could quote a header. Do not publish its message.
        raise RuntimeError('No HTTP reply received for the approved HUD API request.') from None
    with response:
        assert response.geturl() == address
        length = response.headers.get('Content-Length')
        if length is not None and int(length) > BYTE_LIMIT:
            raise ValueError('Reply exceeds the access-test limit; body not read.')
        body = response.read(BYTE_LIMIT + 1)
        assert len(body) <= BYTE_LIMIT and (length is None or len(body) == int(length))
        notices = {name: response.headers[name] for name in RESPONSE_HEADERS if name in response.headers}
        metadata = dict(address=address, method=request.get_method(), user_agent=AGENT,
                        utc=datetime.now(UTC).isoformat(timespec='seconds'), status=response.status,
                        content_type=response.headers.get('Content-Type'), content_length=length,
                        bytes=len(body), sha256=hashlib.sha256(body).hexdigest(),
                        authorization_variable=TOKEN_VARIABLE, approval=APPROVAL, notices=notices)
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    for public_bytes in (body, encoded):
        if token.encode() in public_bytes or SENSITIVE.search(public_bytes):
            raise ValueError('Sensitive content detected; no response bytes or metadata saved.')
    with response_path.open('xb') as output:
        output.write(body)
    with metadata_path.open('xb') as output:
        output.write(encoded)
    print(metadata['utc'], metadata['status'], len(body), 'bytes')
    remaining = notices.get('X-RateLimit-Remaining')
    if 'Retry-After' in notices or (remaining is not None and int(remaining) < QUOTA_RESERVE):
        raise SystemExit('Pause. Review the recorded rate-limit headers before making another call.')
    if metadata['status'] != 200 or not body:
        raise SystemExit('No nonempty HTTP 200 data response; inspect the recorded reply.')
    if arguments.resource != QUARTER_LIST:
        check_quarter(body, address)


if __name__ == '__main__':
    main()
