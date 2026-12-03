"""Inspect one named CDC resource for the county classification access test."""

import argparse
import hashlib
import json
import re
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent
EVIDENCE_NAME = 'evidence'
REQUESTS_NAME = 'requests'
RESOURCES = json.loads((ROOT / 'resources.json').read_text())
ROBOTS = {urlsplit(address).netloc: name for name, (kind, address) in RESOURCES.items() if kind == 'robots'}
PUBLIC_SEARCH_ADDRESSES = {address for kind, address in RESOURCES.values() if kind in {'catalog', 'media-index'}}
PUBLIC_SEARCH_ADDRESSES.add(RESOURCES['nchs-news'][1])
NO_CRAWLING = 'ftp.cdc.gov'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HEADERS = {'User-Agent': AGENT, 'Accept-Encoding': 'identity'}
LIMIT = 10_000_000
TIMEOUT = 45
HIDDEN_TAGS = {'script', 'style'}
CLASSIFICATION_CONTEXT = re.compile(r'.{0,140}(?:urban.rural|NCHS classification|large central metro|urbanization level).{0,220}', re.I)
SENSITIVE_FIELD = re.compile(rb'''name=["'][^"']*(?:token|password|secret|api[_-]?key)[^"']*["']''', re.I)
SAFE_KINDS = {'robots', 'page', 'policy', 'catalog', 'media-index'}
SUFFIXES = {'text/html': '.html', 'text/plain': '.txt', 'application/pdf': '.pdf'}


class NoRedirect(HTTPRedirectHandler):
    """Leave redirects for policy review at the new address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Make no follow-up request."""
        return None


class PageReader(HTMLParser):
    """Display documentation without running scripts or printing query strings."""

    def __init__(self, address):
        """Use the publisher's page address for relative links."""
        super().__init__()
        self.address = address
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        """Display public links from the documentation."""
        if tag in HIDDEN_TAGS:
            self.hidden = True
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                parts = urlsplit(urljoin(self.address, href))
                if parts.scheme == 'https' and not parts.username and not parts.query:
                    print('LINK', parts.geturl())

    def handle_endtag(self, tag):
        """Resume visible text after a script or style element."""
        if tag in HIDDEN_TAGS:
            self.hidden = False

    def handle_data(self, data):
        """Print visible, nonblank text."""
        if not self.hidden and data.strip():
            print(data.strip())


def permit_request(address, kind, output_directory):
    """Validate the allowlisted address and check the exact host's saved robots reply."""
    parts = urlsplit(address)
    if not any(entry == [kind, address] for entry in RESOURCES.values()):
        raise ValueError('Only the named policy and documentation requests are allowed.')
    if parts.scheme != 'https' or parts.netloc not in ROBOTS or parts.fragment:
        raise ValueError('Use only public HTTPS addresses on the named hosts.')
    if parts.query and address not in PUBLIC_SEARCH_ADDRESSES:
        raise ValueError('Unexpected query string.')
    if kind not in SAFE_KINDS:
        raise ValueError('No data request until terms pass.')
    robots_name = ROBOTS[parts.netloc]
    robots_address = RESOURCES[robots_name][1]
    if kind == 'robots':
        assert address == robots_address
        return
    if parts.netloc == NO_CRAWLING:
        raise ValueError('The file server asks clients not to crawl or index it.')
    reply = json.loads((output_directory / REQUESTS_NAME / (robots_name + '.json')).read_text())
    assert reply['address'] == robots_address
    if 400 <= reply['status'] < 500:
        return
    if not 200 <= reply['status'] < 300:
        raise ValueError('No usable robots file for this host.')
    # Inspect the served body even if its media type is not text/plain.
    media_type = reply['content_type'].split(';', 1)[0]
    body = (output_directory / EVIDENCE_NAME / (robots_name + SUFFIXES[media_type])).read_bytes()
    assert hashlib.sha256(body).hexdigest() == reply['sha256']
    policy = RobotFileParser()
    policy.parse(body.decode('utf-8-sig').splitlines())
    if not policy.can_fetch(AGENT, address):
        raise ValueError('Disallowed by the robots file.')
    if policy.crawl_delay(AGENT):
        time.sleep(policy.crawl_delay(AGENT))
    if policy.request_rate(AGENT):
        raise ValueError('Review the request interval before using this host.')


def save_metadata(path, metadata):
    """Do not overwrite evidence from a prior request."""
    with path.open('x') as output:
        output.write(json.dumps(metadata, indent=2) + '\n')


def main():
    """Fetch one named resource without signing in, following links or accepting terms."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=sorted(RESOURCES))
    parser.add_argument('--run-directory', type=Path, required=True,
                        help='Directory for evidence and request metadata. Use a fresh one to rerun.')
    arguments = parser.parse_args()
    resource = arguments.resource
    output_directory = arguments.run_directory
    requests = output_directory / REQUESTS_NAME
    evidence = output_directory / EVIDENCE_NAME
    requests.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    kind, address = RESOURCES[resource]
    permit_request(address, kind, output_directory)
    log = requests / (resource + '.json')
    if log.exists():
        raise FileExistsError('Keep the original evidence. Use a fresh evidence directory to rerun.')
    request = Request(address, headers=HEADERS)
    try:
        response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        # Record the reply to this request only. Do not use the error as permission.
        response = error
    with response:
        length = response.headers.get('Content-Length')
        if length is not None and int(length) > LIMIT:
            raise ValueError('Response too large. Request headers only.')
        body = response.read(LIMIT + 1)
        assert len(body) <= LIMIT and (length is None or len(body) == int(length))
        media_type = response.headers.get_content_type()
        metadata = dict(address=address, utc=datetime.now(UTC).isoformat(timespec='seconds'),
                        method=request.get_method(), status=response.status,
                        content_type=response.headers.get('Content-Type'), content_length=length,
                        bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        location = response.headers.get('Location')
        if location:
            target = urlsplit(urljoin(address, location))
            if target.scheme == 'https' and not target.username and not target.query:
                metadata['redirect_not_followed'] = target.geturl()
        save_metadata(log, metadata)
        print(json.dumps(metadata, indent=2))
        if media_type == 'text/html' and SENSITIVE_FIELD.search(body):
            raise ValueError('Sensitive field. Kept request metadata only.')
        is_report = resource == 'methodology-2013' and media_type == 'application/pdf'
        if (is_report or kind in {'policy', 'robots'}) and (response.status == 200 or kind == 'robots'):
            path = evidence / (resource + SUFFIXES[media_type])
            with path.open('xb') as output:
                output.write(body)
            save_metadata(Path(str(path) + '.json'), metadata)
        if response.status != 200:
            raise SystemExit(f'HTTP {response.status}. Request stopped.')
        if kind == 'catalog':
            catalog = json.loads(body)
            assert len(catalog['results']) == catalog['resultSetSize'], 'Not all matches returned.'
            print('Catalog matches:', catalog['resultSetSize'])
            for result in catalog['results']:
                print(result['resource']['id'], result['resource']['name'])
                for excerpt in CLASSIFICATION_CONTEXT.findall(result['resource'].get('description', '')):
                    print('  ', excerpt.strip())
        elif kind == 'media-index':
            catalog = json.loads(body)
            assert catalog['meta']['status'] == 200, 'Search did not complete.'
            print('Matched media titles:', [result['name'] for result in catalog['results']])
        elif media_type == 'text/html':
            PageReader(address).feed(body.decode('utf-8', errors='replace'))
        elif media_type == 'text/plain':
            print(body.decode('utf-8-sig'))


if __name__ == '__main__':
    main()
