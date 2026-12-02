"""Read the public HUD User crosswalk pages. Never sign in or request a data file."""

import argparse
import hashlib
import json
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

HOST = 'https://www.huduser.gov'
ROBOTS = 'q002-hud-robots'
PATHS = {
    ROBOTS: '/robots.txt',
    'q002-api-terms': '/portal/dataset/api-terms-of-service.html',
    'q002-api-guide': '/portal/dataset/uspszip-api.html',
    'q002-file-guide': '/portal/datasets/usps_crosswalk.html',
}
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HEADERS = {'User-Agent': AGENT, 'Accept-Encoding': 'identity'}
TIMEOUT_SECONDS = 45
BYTE_LIMIT = 10_000_000
MINIMUM_INTERVAL = 1
TOKEN_VARIABLE = 'HUD_API_TOKEN'
BODY_SUFFIX = '.txt'
METADATA_SUFFIX = '.txt.json'
# Do not save a page that embeds a credential, session value or challenge payload.
SENSITIVE = re.compile(rb'''(?:["'](?:token|password|api[_-]?key|nonce|challenge|sessionid)["']\s*:\s*["'][^"']+|(?:nonce|integrity_token)\s*=\s*["'][^"']+|[?&](?:token|key|api[_-]?key|access_token|signature|password)=[^&\s"']+|Bearer\s+[A-Za-z0-9_-]{16,})''', re.I)


class DoNotRedirect(HTTPRedirectHandler):
    """Keep redirects as evidence; never follow them into a sign-in or another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Stop before a second request."""
        return None


def respect_robots(directory, address):
    """Apply Q-002 before fetching a documentation page on this host."""
    reply = json.loads((directory / (ROBOTS + METADATA_SUFFIX)).read_bytes())
    assert reply['address'] == HOST + PATHS[ROBOTS]
    if 400 <= reply['status'] < 500:
        time.sleep(MINIMUM_INTERVAL)
        return
    if not 200 <= reply['status'] < 300:
        raise ValueError('No usable robots reply. Stop before the public pages.')
    body = (directory / (ROBOTS + BODY_SUFFIX)).read_bytes()
    assert hashlib.sha256(body).hexdigest() == reply['sha256']
    policy = RobotFileParser()
    policy.parse(body.decode('utf-8-sig').splitlines())
    if not policy.can_fetch(AGENT, address):
        raise ValueError('Disallowed by HUD User robots rules.')
    if policy.request_rate(AGENT):
        raise ValueError('Review the published request interval before proceeding.')
    time.sleep(max(MINIMUM_INTERVAL, policy.crawl_delay(AGENT) or 0))


def main():
    """Save one ordinary GET reply and its provenance. The credential is never sent."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=PATHS)
    parser.add_argument('directory', type=Path, help='Use a new evidence directory for a repeat inspection.')
    arguments = parser.parse_args()
    directory = arguments.directory
    directory.mkdir(parents=True, exist_ok=True)
    body_path = directory / (arguments.resource + BODY_SUFFIX)
    metadata_path = directory / (arguments.resource + METADATA_SUFFIX)
    if body_path.exists() or metadata_path.exists():
        raise FileExistsError('Do not overwrite earlier replies.')
    address = HOST + PATHS[arguments.resource]
    if arguments.resource != ROBOTS:
        respect_robots(directory, address)
    request = Request(address, headers=HEADERS)
    try:
        response = build_opener(DoNotRedirect()).open(request, timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        # Record HTTP error pages without treating them as policy text.
        response = error
    with response:
        length = response.headers.get('Content-Length')
        if length is not None and int(length) > BYTE_LIMIT:
            raise ValueError('Reply exceeds the access-test limit.')
        body = response.read(BYTE_LIMIT + 1)
        assert len(body) <= BYTE_LIMIT and (length is None or len(body) == int(length))
        metadata = dict(address=address, utc=datetime.now(UTC).isoformat(timespec='seconds'),
                        method=request.get_method(), status=response.status, user_agent=AGENT,
                        content_type=response.headers.get('Content-Type'), content_length=length,
                        bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    token = os.environ.get(TOKEN_VARIABLE)
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    if token and (token.encode() in body or token.encode() in encoded) or SENSITIVE.search(body):
        raise ValueError('Possible secret in public reply. Nothing saved or printed.')
    with body_path.open('xb') as output:
        output.write(body)
    with metadata_path.open('xb') as output:
        output.write(encoded)
    print(address, metadata['status'], len(body), 'bytes')
    if metadata['status'] != 200 or not body:
        raise SystemExit('Did not receive a nonempty HTTP 200 document. Review the saved reply.')


if __name__ == '__main__':
    main()
