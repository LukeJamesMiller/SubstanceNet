"""Inspect named public resources for the CDC provisional county overdose counts test."""

import argparse
import hashlib
import json
import os
import re
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener
from urllib.robotparser import RobotFileParser

from access_test.row_09.probe import AGENT, HEADERS, LIMIT, NoRedirect, SENSITIVE_FIELD, TIMEOUT

ROOT = Path(__file__).resolve().parent
RESOURCES = json.loads((ROOT / 'resources.json').read_text())
HOST_RULES = {urlsplit(address).hostname: name for name, (kind, address) in RESOURCES.items() if kind == 'robots'}
EVIDENCE = 'evidence'
REPLIES = 'requests'
APPROVED_QUERY = 'Q-009 API test'
COUNTY_PROFILE = 'county-metadata'
USE_POLICY = 'works-current'
PUBLIC_LICENSE = 'Public Domain U.S. Government'
NON_ENDORSEMENT = b'You cannot use government materials in a way that implies endorsement by a government agency, official, or employee.'
DATASET_ID = 'gb4e-yj24'
SAFE_KINDS = {'robots', 'policy', 'license metadata', 'document', 'file headers', APPROVED_QUERY}
FILE_KIND = 'file headers'
MINIMUM_DELAY = 1
VENDOR_DOCUMENT_HOST = 'dev.socrata.com'
BODY_SUFFIX = '.txt'
METADATA_SUFFIX = '.json'
TOKEN_VARIABLE = 'HUD_API_TOKEN'
EXTRA_PATTERN = re.compile(rb'''(?:Bearer\s+[a-z0-9._-]{12,}|(?:csrf[_-]?token|password|signature|api[_-]?key)["']?\s*[:=]\s*["'][^\s"']+)''', re.I)


class PublicLinks(HTMLParser):
    """Print public same-site documentation links, never form values or script text."""

    def __init__(self, address, host_rules):
        """Resolve relative links against the inspected page."""
        super().__init__()
        self.address = address
        self.host_rules = host_rules

    def handle_starttag(self, tag, attrs):
        """Report only uncredentialed HTTPS links on inspected hosts."""
        if tag != 'a':
            return
        href = dict(attrs).get('href')
        if not href:
            return
        target = urlsplit(urljoin(self.address, href))
        if (target.scheme == 'https' and target.hostname in self.host_rules and not target.username
                and not target.query and not target.fragment and not sensitive(target.path.encode())):
            print('Link:', target.geturl())


def write_new(path, content):
    """Never overwrite an earlier reply."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as output:
        output.write(content)


def sensitive(content):
    """Do not preserve or print credential-like content."""
    secret = os.environ.get(TOKEN_VARIABLE)
    return bool(SENSITIVE_FIELD.search(content) or EXTRA_PATTERN.search(content) or
                (secret and secret.encode() in content))


def check_robots(directory, address, host_rules, resources):
    """Read the host's recorded robots reply; enforce Q-002 and its delay."""
    identifier = host_rules[urlsplit(address).hostname]
    metadata = json.loads((directory / REPLIES / (identifier + METADATA_SUFFIX)).read_bytes())
    assert metadata['address'] == resources[identifier][1] and metadata['user_agent'] == AGENT
    if 400 <= metadata['status'] < 500:
        time.sleep(MINIMUM_DELAY)
        return
    if not 200 <= metadata['status'] < 300 or not metadata['body_saved']:
        raise ValueError('No usable robots reply. Stop on this host.')
    rules = (directory / EVIDENCE / (identifier + BODY_SUFFIX)).read_bytes()
    assert hashlib.sha256(rules).hexdigest() == metadata['sha256']
    policy = RobotFileParser()
    policy.parse(rules.decode('utf-8-sig').splitlines())
    if not policy.can_fetch(AGENT, address) or policy.request_rate(AGENT):
        raise ValueError('Disallowed path or rate requiring review. Stop.')
    time.sleep(max(MINIMUM_DELAY, policy.crawl_delay(AGENT) or 0))


def reviewed_body(directory, identifier, resources=RESOURCES):
    """Read the saved public notice only if it matches its successful request record."""
    metadata = json.loads((directory / REPLIES / (identifier + METADATA_SUFFIX)).read_bytes())
    assert metadata['address'] == resources[identifier][1] and metadata['status'] == 200
    content = (directory / EVIDENCE / (identifier + BODY_SUFFIX)).read_bytes()
    assert hashlib.sha256(content).hexdigest() == metadata['sha256']
    return content


def check_q009(directory):
    """Require the table-specific license and the linked condition accepted in Q-009."""
    profile = json.loads(reviewed_body(directory, COUNTY_PROFILE))
    assert profile['id'] == DATASET_ID and profile['license']['name'] == PUBLIC_LICENSE
    assert profile['license']['termsLink'] == RESOURCES['works-policy'][1]
    assert NON_ENDORSEMENT in reviewed_body(directory, USE_POLICY)


def inspect(directory, identifier, *, resources=RESOURCES, host_rules=HOST_RULES,
            allowed_kinds=SAFE_KINDS, data_kinds=(APPROVED_QUERY,), preflight=check_q009):
    """Issue one allowlisted request without sign-in or redirection."""
    kind, address = resources[identifier]
    if kind not in allowed_kinds or urlsplit(address).scheme != 'https' or sensitive(address.encode()):
        raise ValueError('Unexpected kind or address.')
    log = directory / REPLIES / (identifier + METADATA_SUFFIX)
    body = directory / EVIDENCE / (identifier + BODY_SUFFIX)
    sidecar = Path(str(body) + METADATA_SUFFIX)
    if log.exists() or body.exists() or sidecar.exists():
        raise FileExistsError('Use a fresh directory to repeat an inspection.')
    if kind in data_kinds:
        preflight(directory)
    if kind != 'robots':
        check_robots(directory, address, host_rules, resources)
    method = 'HEAD' if kind == FILE_KIND else 'GET'
    request = Request(address, method=method, headers=HEADERS)
    try:
        response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        # A redirect or denial is evidence, never permission.
        response = error
    with response:
        length = response.headers.get('Content-Length')
        if method == 'GET' and length is not None and int(length) > LIMIT:
            raise ValueError('Response exceeds the access-test size limit.')
        content = response.read(LIMIT + 1) if method == 'GET' else b''
        assert len(content) <= LIMIT and (method == 'HEAD' or length is None or len(content) == int(length))
        metadata = dict(address=address, method=method, user_agent=AGENT, status=response.status,
                        utc=datetime.now(UTC).isoformat(timespec='seconds'), content_length=length,
                        content_type=response.headers.get('Content-Type'), bytes=len(content),
                        sha256=hashlib.sha256(content).hexdigest(), kind=kind)
        if response.headers.get('Location'):
            target = urlsplit(urljoin(address, response.headers['Location']))
            if target.scheme == 'https' and not target.username and not target.query:
                metadata['redirect_not_followed'] = target.geturl()
    # The platform documentation (including its HTML 404 template) has a separate NC license.
    vendor_document = urlsplit(address).hostname == VENDOR_DOCUMENT_HOST
    metadata['body_saved'] = method == 'GET' and not sensitive(content) and not vendor_document
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    if sensitive(encoded):
        raise ValueError('Sensitive metadata. Nothing saved.')
    if metadata['body_saved']:
        write_new(body, content)
        write_new(sidecar, encoded)
    write_new(log, encoded)
    print(method, address, metadata['status'], 'Body saved:', metadata['body_saved'])
    if metadata['status'] == 200 and metadata['content_type'].startswith('text/html'):
        PublicLinks(address, host_rules).feed(content.decode('utf-8', errors='replace'))
    if metadata['status'] != 200:
        raise SystemExit('Expected HTTP 200. See request metadata.')
    if method == 'GET' and not metadata['body_saved']:
        raise SystemExit('Body not retained for publication. See request metadata.')


def main():
    """Read or test a single named resource after the host preflight."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=RESOURCES)
    parser.add_argument('--directory', type=Path, required=True)
    arguments = parser.parse_args()
    inspect(arguments.directory, arguments.resource)


if __name__ == '__main__':
    main()
