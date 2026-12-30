"""Test the public CDC county pages specifically authorized by Q-011."""

import argparse
import hashlib
import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, build_opener

from access_test.row_09.probe import HEADERS, LIMIT, NoRedirect
from access_test.row_10.probe import check_robots, sensitive, write_new
from access_test.row_14.probe import HOST_RULES, RESOURCES

ARTIFACTS = Path(__file__).resolve().relative_to(Path.cwd()).parent
SOURCE = ARTIFACTS.parent
READ_TIMEOUT = 20
HOST_SPACING = 3
RULING_SENTENCE = 'I authorize access, analysis, machine-learning use, and redistribution of CDC’s published county opioid dispensing aggregates for SubstanceNet.'
ARCHIVE_BASE = 'https://archive.cdc.gov/www_cdc_gov/drugoverdose/rxrate-maps/'
SEARCH_BASE = 'https://search.cdc.gov/srch/internet/browse2?'
ADDRESSES = {
    'current': RESOURCES['current-maps'][1],
    'archive-2016': ARCHIVE_BASE + 'county2016.html',
    'archive-2017': ARCHIVE_BASE + 'county2017.html',
    'archive-2018': ARCHIVE_BASE + 'county2018.html',
    'archive-2020': ARCHIVE_BASE + 'county2020.html',
    'geography-note': SEARCH_BASE + 'wt=json&q=%22opioid%20dispensing%22%20AND%20%22prescriber%22%20AND%20%222019%22&rows=15&fl=title,url,description',
}
TOKEN = re.compile(rb'\b(?:sk|pk|tk|eyJ[a-zA-Z0-9_-]*)\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{8,}\b|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----')


def guard(content):
    """Screen raw and URL-decoded bytes without logging matches."""
    decoded = unquote(content.decode('utf-8', errors='replace')).encode()
    return any(sensitive(candidate) or TOKEN.search(candidate) for candidate in (content, decoded))


def preflight(address):
    """Require the owner authorization and reuse the existing named robots reply."""
    questions = Path('QUESTIONS.md').read_text()
    ruling_text = questions.split('## Q-011 (', maxsplit=1)[1].split('## Q-012 (', maxsplit=1)[0]
    assert RULING_SENTENCE in ruling_text
    check_robots(SOURCE, address, HOST_RULES, RESOURCES)
    time.sleep(HOST_SPACING)


def fetch(identifier, method):
    """Make one bounded request and save guarded bytes separately from metadata."""
    address = ADDRESSES[identifier]
    preflight(address)
    request_path = ARTIFACTS / 'requests' / (identifier + '-' + method.lower() + '.json')
    assert not request_path.exists(), 'Do not repeat the same test request.'
    request = Request(address, method=method, headers=HEADERS)
    metadata = {'address': address, 'method': method, 'authorization': 'Q-011',
                'utc': datetime.now(UTC).isoformat(timespec='seconds'), 'body_saved': False}
    try:
        try:
            response = build_opener(NoRedirect()).open(request, timeout=READ_TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            length = response.headers.get('Content-Length')
            metadata.update(status=response.status, content_length=length,
                            content_type=response.headers.get('Content-Type'))
            redirect = response.headers.get('Location')
            if redirect:
                target = urlsplit(urljoin(address, redirect))
                if target.scheme == 'https' and not target.username and not target.query and not guard(target.geturl().encode()):
                    metadata['redirect_not_followed'] = target.geturl()
            if method == 'GET' and length and int(length) > LIMIT:
                raise ValueError('Advertised body exceeds 10 MB. Do not read it.')
            if method == 'GET':
                content = response.read(LIMIT + 1)
                if len(content) > LIMIT:
                    raise ValueError('Actual body exceeds 10 MB. Do not retain it.')
                if length and len(content) != int(length):
                    raise ValueError('Response did not match Content-Length. Do not retain it.')
                metadata.update(bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
                if guard(content):
                    metadata['condition'] = 'Body withheld by publication credential guard.'
                else:
                    body_path = ARTIFACTS / 'evidence' / (identifier + '.response')
                    write_new(body_path, content)
                    metadata.update(body_saved=True, body_path=str(body_path))
    except (URLError, TimeoutError, ValueError) as error:
        # Avoid recording unexpected URL content or sensitive values in error messages.
        metadata.update(error=type(error).__name__)
        if isinstance(error, ValueError):
            metadata['condition'] = str(error) if str(error).endswith(('read it.', 'retain it.')) else 'Malformed response.'
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    assert not guard(encoded), 'Metadata is not publishable.'
    write_new(request_path, encoded)
    print(identifier, method, metadata.get('status', 'Transport error'), 'body saved:', metadata['body_saved'])


def main():
    """Run a single named test from the root of the worktree."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('identifier', choices=ADDRESSES)
    parser.add_argument('--method', choices=['GET', 'HEAD'], default='GET')
    arguments = parser.parse_args()
    fetch(arguments.identifier, arguments.method)


if __name__ == '__main__':
    main()
