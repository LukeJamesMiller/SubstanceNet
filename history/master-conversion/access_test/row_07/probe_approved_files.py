"""Request one of the two NCHS county classification file bodies approved in Q-008."""

import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from probe import AGENT, LIMIT, NoRedirect, TIMEOUT
from probe_file_links import (
    EVIDENCE, FILES, HEADERS, JSON_SUFFIX, PAGES, PREFIX, REPLIES, SECRET_PATTERN,
    TOKEN_VARIABLE, check_policy, write_new,
)

APPROVAL = 'Q-008'
DENIED_PAGES = ('classification', 'reuse')
SOURCE_HEADERS = ('Last-Modified', 'ETag', 'Link', 'Content-Disposition', 'Content-Language')
SUCCESS = 200


def check_preflight(year, directory):
    """Require the reviewed documentation gaps, successful HEAD and applicable robots reply."""
    for name in DENIED_PAGES:
        path = directory / EVIDENCE / (PREFIX + name + '.txt')
        reply = json.loads(Path(str(path) + JSON_SUFFIX).read_bytes())
        assert reply['address'] == PAGES[name] and reply['status'] == 403
        assert hashlib.sha256(path.read_bytes()).hexdigest() == reply['sha256']
    head = json.loads((directory / REPLIES / (PREFIX + year + JSON_SUFFIX)).read_bytes())
    address = FILES[year]
    assert head['address'] == address and head['method'] == 'HEAD'
    assert head['status'] == SUCCESS and 0 < int(head['content_length']) <= LIMIT
    check_policy(directory, address)


def fetch_file(year, directory):
    """Issue a bounded direct GET without credentials. Never replace an earlier test."""
    address = FILES[year]
    destination = directory / EVIDENCE / address.rsplit('/', 1)[1]
    sidecar = Path(str(destination) + JSON_SUFFIX)
    if destination.exists() or sidecar.exists():
        raise FileExistsError('Repeat the test in another directory.')
    check_preflight(year, directory)
    request = Request(address, headers=HEADERS)
    try:
        response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        # Preserve the status but not an error page under the data file name.
        response = error
    with response:
        length = response.headers.get('Content-Length')
        if length is not None and int(length) > LIMIT:
            raise ValueError('Body exceeds the access-test size limit.')
        content = response.read(LIMIT + 1) if response.status == SUCCESS else b''
        if len(content) > LIMIT:
            raise ValueError('Body exceeds the access-test size limit.')
        if response.status == SUCCESS:
            assert content and (length is None or int(length) == len(content))
        metadata = dict(approval=APPROVAL, address=address, utc=datetime.now(UTC).isoformat(timespec='seconds'),
                        user_agent=AGENT, method=request.get_method(), status=response.status,
                        content_type=response.headers.get('Content-Type'), content_length=length,
                        bytes=len(content), body_saved=bool(content), sha256=hashlib.sha256(content).hexdigest(),
                        source_headers={name: response.headers[name] for name in SOURCE_HEADERS if name in response.headers})
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    token = os.environ.get(TOKEN_VARIABLE)
    for payload in (encoded, content):
        if SECRET_PATTERN.search(payload) or (token and token.encode() in payload):
            raise ValueError('Sensitive response. Nothing saved.')
    if content:
        write_new(destination, content)
    write_new(sidecar, encoded)
    print(year, request.get_method(), metadata['status'], metadata['bytes'], metadata['sha256'])
    if metadata['status'] != SUCCESS:
        raise ValueError('Data request failed; see the recorded HTTP status.')


def main():
    """Select one approved file and a directory for its unmodified response and sidecar."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('year', choices=FILES)
    parser.add_argument('directory', type=Path)
    arguments = parser.parse_args()
    fetch_file(arguments.year, arguments.directory)


if __name__ == '__main__':
    main()
