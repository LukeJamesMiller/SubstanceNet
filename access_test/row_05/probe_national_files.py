"""Inspect the public HUD Exchange pages and three file headers named in Q-003."""

import argparse
import hashlib
import json
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser

from probe import HTML_FIELD, LIMIT, StopAtRedirect, TIMEOUT_SECONDS

WEB = 'https://www.hudexchange.info'
FILES = 'https://files.hudexchange.info'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HEADERS = {'User-Agent': AGENT, 'Accept-Encoding': 'identity'}
MINIMUM_DELAY_SECONDS = 1
ROBOTS = {WEB: 'web-robots', FILES: 'file-robots'}
PAGES = {
    'web-robots': WEB + '/robots.txt',
    'file-robots': FILES + '/robots.txt',
    'policy': WEB + '/website-privacy-policies/',
    'index': WEB + '/programs/coc/gis-tools/',
}
ARCHIVES = {
    str(year): f'{FILES}/resources/documents/CoC_GIS_National_Boundary_{year}.zip'
    for year in (2023, 2024, 2025)
}
RESOURCES = PAGES | ARCHIVES
EVIDENCE = 'evidence'
REQUESTS = 'requests'
PREFIX = 'q003-'
BODY_SUFFIX = '.txt'
METADATA_SUFFIX = '.json'
TOKEN_VARIABLE = 'HUD_API_TOKEN'
SENSITIVE = re.compile(rb'''(?:Bearer\s+[a-z0-9._-]{12,}|[?&](?:key|token|signature|api[_-]?key|access_token)=[^&\s"']+|(?:nonce|password|csrf[_-]?token)\s*[=:]\s*["'][^"']+)''', re.I)


def save_new(path, content):
    """Preserve prior evidence when the probe is rerun."""
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('xb') as output:
        output.write(content)


def apply_robots(directory, address):
    """Check the matching host's robot reply, including the Q-002 status rules."""
    parts = urlsplit(address)
    identifier = ROBOTS[f'{parts.scheme}://{parts.netloc}']
    reply_path = directory / REQUESTS / (PREFIX + identifier + METADATA_SUFFIX)
    reply = json.loads(reply_path.read_bytes())
    assert reply['address'] == PAGES[identifier] and reply['user_agent'] == AGENT
    if 400 <= reply['status'] < 500:
        time.sleep(MINIMUM_DELAY_SECONDS)
        return
    if not 200 <= reply['status'] < 300:
        raise ValueError('No usable robots reply. Stop on this host.')
    if not reply['body_saved']:
        raise ValueError('Cannot inspect a sensitive robots reply.')
    body = (directory / EVIDENCE / (PREFIX + identifier + BODY_SUFFIX)).read_bytes()
    assert hashlib.sha256(body).hexdigest() == reply['sha256']
    policy = RobotFileParser()
    policy.parse(body.decode('utf-8-sig').splitlines())
    if not policy.can_fetch(AGENT, address) or policy.request_rate(AGENT):
        raise ValueError('Path disallowed or request rate needs review.')
    time.sleep(max(MINIMUM_DELAY_SECONDS, policy.crawl_delay(AGENT) or 0))


def inspect(directory, resource):
    """GET a named public page, or HEAD a named archive. Never GET an archive."""
    address = RESOURCES[resource]
    stem = PREFIX + resource
    body_path = directory / EVIDENCE / (stem + BODY_SUFFIX)
    reply_path = directory / REQUESTS / (stem + METADATA_SUFFIX)
    sidecar = body_path.with_suffix(BODY_SUFFIX + METADATA_SUFFIX)
    if reply_path.exists() or body_path.exists() or sidecar.exists():
        raise FileExistsError('Use a new directory to repeat this inspection.')
    if resource not in ROBOTS.values():
        apply_robots(directory, address)
    method = 'HEAD' if resource in ARCHIVES else 'GET'
    request = Request(address, headers=HEADERS, method=method)
    try:
        response = build_opener(StopAtRedirect()).open(request, timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        # Refusals and redirects are evidence, not permission to try another method.
        response = error
    with response:
        length = response.headers.get('Content-Length')
        if method == 'GET' and length is not None and int(length) > LIMIT:
            raise ValueError('Public document exceeds the access-test limit.')
        body = response.read(LIMIT + 1) if method == 'GET' else b''
        assert len(body) <= LIMIT
        assert method == 'HEAD' or length is None or int(length) == len(body)
        metadata = dict(address=address, method=method, user_agent=AGENT, status=response.status,
                        utc=datetime.now(UTC).isoformat(timespec='seconds'),
                        content_type=response.headers.get('Content-Type'), content_length=length,
                        bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    # The Exchange has served an HTML error page containing a form-token field.
    token = os.environ.get(TOKEN_VARIABLE)
    unsafe_body = HTML_FIELD.search(body) or SENSITIVE.search(body) or (token and token.encode() in body)
    metadata['body_saved'] = method == 'GET' and not bool(unsafe_body)
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    if (token and token.encode() in encoded) or SENSITIVE.search(encoded):
        raise ValueError('Sensitive reply metadata. Nothing saved.')
    if metadata['body_saved']:
        save_new(body_path, body)
        save_new(sidecar, encoded)
    save_new(reply_path, encoded)
    print(method, address, metadata['status'], length, 'Content-Length;', len(body), 'body bytes; saved:', metadata['body_saved'])
    if metadata['status'] != 200 or unsafe_body:
        raise SystemExit('Not a usable HTTP 200 reply. See the request record.')


def main():
    """Require a named resource and a destination for this inspection."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=RESOURCES)
    parser.add_argument('directory', type=Path)
    arguments = parser.parse_args()
    inspect(arguments.directory, arguments.resource)


if __name__ == '__main__':
    main()
