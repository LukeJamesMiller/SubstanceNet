"""Check the two CDC public pages and two exact file addresses in Q-004."""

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

from probe import AGENT, LIMIT, NoRedirect, SENSITIVE_FIELD, TIMEOUT

HEADERS = {'User-Agent': AGENT, 'Accept-Encoding': 'identity'}
HOST_ROBOTS = {'www.cdc.gov': 'web-robots', 'ftp.cdc.gov': 'file-robots'}
FILE_BASE = 'https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/'
FILES = {'2023': FILE_BASE + 'NCHSUR2023_3156.csv',
         '2013': FILE_BASE + 'NCHSURCodes2013-Past-Version.xlsx'}
PAGES = {'web-robots': 'https://www.cdc.gov/robots.txt',
         'file-robots': 'https://ftp.cdc.gov/robots.txt',
         'classification': 'https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html',
         'reuse': 'https://www.cdc.gov/other/agencymaterials.html'}
RESOURCES = PAGES | FILES
MINIMUM_DELAY = 1
PREFIX = 'q004-'
REPLIES = 'requests'
EVIDENCE = 'evidence'
JSON_SUFFIX = '.json'
TEXT_SUFFIX = '.txt'
TOKEN_VARIABLE = 'HUD_API_TOKEN'
SECRET_PATTERN = re.compile(rb'''(?:Bearer\s+[a-z0-9._-]{12,}|[?&](?:key|token|signature|api[_-]?key|access_token)=[^&\s"']+|(?:nonce|password|csrf[_-]?token)\s*[=:]\s*["'][^"']+)''', re.I)


def write_new(path, content):
    """Keep each reply unchanged and never overwrite earlier evidence."""
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('xb') as output:
        output.write(content)


def check_policy(directory, address):
    """Apply Q-002 to the matching host before a direct page or header request."""
    identifier = HOST_ROBOTS[urlsplit(address).hostname]
    stem = PREFIX + identifier
    metadata = json.loads((directory / REPLIES / (stem + JSON_SUFFIX)).read_bytes())
    assert metadata['address'] == PAGES[identifier] and metadata['user_agent'] == AGENT
    if 400 <= metadata['status'] < 500:
        time.sleep(MINIMUM_DELAY)
        return
    if not 200 <= metadata['status'] < 300 or not metadata['body_saved']:
        raise ValueError('No usable robots reply. Stop on this host.')
    rules = (directory / EVIDENCE / (stem + TEXT_SUFFIX)).read_bytes()
    assert hashlib.sha256(rules).hexdigest() == metadata['sha256']
    policy = RobotFileParser()
    policy.parse(rules.decode('utf-8-sig').splitlines())
    if not policy.can_fetch(AGENT, address) or policy.request_rate(AGENT):
        raise ValueError('Disallowed path or rate requiring review. Stop.')
    time.sleep(max(MINIMUM_DELAY, policy.crawl_delay(AGENT) or 0))


def inspect(directory, identifier):
    """Read one public document or inspect file headers. Never GET a data file."""
    address = RESOURCES[identifier]
    stem = PREFIX + identifier
    reply_path = directory / REPLIES / (stem + JSON_SUFFIX)
    body_path = directory / EVIDENCE / (stem + TEXT_SUFFIX)
    sidecar = body_path.with_suffix(TEXT_SUFFIX + JSON_SUFFIX)
    if reply_path.exists() or body_path.exists() or sidecar.exists():
        raise FileExistsError('Use a new directory for another inspection.')
    if identifier not in HOST_ROBOTS.values():
        check_policy(directory, address)
    method = 'HEAD' if identifier in FILES else 'GET'
    request = Request(address, method=method, headers=HEADERS)
    try:
        response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        # Record the refusal or redirect without trying an alternate client.
        response = error
    with response:
        length = response.headers.get('Content-Length')
        if method == 'GET' and length is not None and int(length) > LIMIT:
            raise ValueError('Document exceeds 10 MB.')
        content = response.read(LIMIT + 1) if method == 'GET' else b''
        assert len(content) <= LIMIT
        assert method == 'HEAD' or length is None or int(length) == len(content)
        metadata = dict(address=address, method=method, user_agent=AGENT, status=response.status,
                        utc=datetime.now(UTC).isoformat(timespec='seconds'), content_length=length,
                        content_type=response.headers.get('Content-Type'), bytes=len(content),
                        sha256=hashlib.sha256(content).hexdigest())
    token = os.environ.get(TOKEN_VARIABLE)
    sensitive = SECRET_PATTERN.search(content) or SENSITIVE_FIELD.search(content) or (token and token.encode() in content)
    metadata['body_saved'] = method == 'GET' and not bool(sensitive)
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    if SECRET_PATTERN.search(encoded) or (token and token.encode() in encoded):
        raise ValueError('Sensitive metadata; nothing saved.')
    if metadata['body_saved']:
        write_new(body_path, content)
        write_new(sidecar, encoded)
    write_new(reply_path, encoded)
    print(method, address, metadata['status'], 'Content-Length:', length, 'Body saved:', metadata['body_saved'])
    if metadata['status'] != 200 or sensitive:
        raise SystemExit('No usable HTTP 200 reply. See the request metadata.')


def main():
    """Inspect one named resource after reading its host policy."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=RESOURCES)
    parser.add_argument('directory', type=Path)
    arguments = parser.parse_args()
    inspect(arguments.directory, arguments.resource)


if __name__ == '__main__':
    main()
