"""Inspect one allowlisted public resource for the HIDTA county designation access test."""

import argparse
import hashlib
import json
import re
import sys
import time
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent
RESOURCES = json.loads((ROOT / 'resources.json').read_text())
AGENT = 'SubstanceNet/1.0 (public data access test)'
TIMEOUT = 45
LIMIT = 10_000_000
SENSITIVE = re.compile(rb'''(?:["']nonces?["']\s*:\s*["'{]|name=["'][^"']*(?:token|password|secret|api[_-]?key)[^"']*["']\s+value=["'][^"']+|[?&](?:token|key|api[_-]?key|access_token|signature|password)=[^\s&"']+)''', re.I)
LEDGER = 'requests.json'
REQUEST_DIR = 'requests'
EVIDENCE_DIR = 'evidence'
TERMS = ROOT.parent / 'row_03' / 'evidence'
WHITEHOUSE = 'www.whitehouse.gov'
WHITEHOUSE_ROBOTS = TERMS / 'whitehouse-robots.txt'
ROBOTS = {urlsplit(address).netloc: name for name, (kind, address) in RESOURCES.items() if kind == 'robots'}
SAFE_KINDS = {'page', 'policy', 'robots', 'index', 'data', 'head'}
# Data eligibility is route-specific. Never infer it from a successful response.
WHITEHOUSE_POLICIES = (TERMS / 'wh-copyright.html', TERMS / 'wh-privacy.html', WHITEHOUSE_ROBOTS)
APPROVED = dict.fromkeys(('wh-report21-head', 'wh-report26-head'), WHITEHOUSE_POLICIES)
GOVINFO_POLICIES = (ROOT / "evidence" / "govinfo-policy.html", ROOT / "evidence" / "govinfo-robots.txt")
APPROVED.update({name: GOVINFO_POLICIES for name in RESOURCES if name.startswith("notice-") and name.endswith("-head")})
APPROVED["notice-2024-24949"] = GOVINFO_POLICIES
APPROVED["wh-report21"] = WHITEHOUSE_POLICIES
APPROVED["wh-release25"] = WHITEHOUSE_POLICIES
SUFFIX = {'text/html': '.html', 'text/plain': '.txt', 'application/pdf': '.pdf', 'application/json': '.txt', 'application/xml': '.xml', 'text/xml': '.xml'}
HIDDEN = {'script', 'style'}
# Each test proves a different published form. Reject landing pages and empty files.
DATA_SIGNATURES = {
    'notice-2024-24949': ('text/html', (b'2024-24949', b'Yavapai County', b'Stearns County')),
    'wh-report21': ('application/pdf', (b'%PDF-', b'%%EOF')),
    'wh-release25': ('text/html', (b'St. Joseph County', b'Rogers County')),
}


class StopRedirect(HTTPRedirectHandler):
    """Stop on redirects so the destination can be reviewed independently."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Do not issue a second request."""
        return None


class Visible(HTMLParser):
    """Inspect public page text and ordinary links without executing page code."""

    def __init__(self, address):
        """Resolve relative links against their page."""
        super().__init__()
        self.address = address
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        """Show public links only. Do not display scripts, forms or hidden fields."""
        if tag in HIDDEN:
            self.hidden = True
        if tag == 'a' and dict(attrs).get('href'):
            parts = urlsplit(urljoin(self.address, dict(attrs)['href']))
            if parts.scheme in {'https', 'http'} and not parts.username:
                # Never display a link's query values. Follow no link automatically.
                print('LINK', parts._replace(query='', fragment='').geturl())

    def handle_endtag(self, tag):
        """Resume visible text outside script and style elements."""
        if tag in HIDDEN:
            self.hidden = False

    def handle_data(self, data):
        """Display nonblank visible text for policy and documentation review."""
        if not self.hidden and data.strip():
            print(data.strip())


def verify(body):
    """Read evidence only when its address, byte count and hash are recorded."""
    metadata = json.loads(Path(str(body) + '.json').read_text())
    content = body.read_bytes()
    assert metadata['address'] and len(content) == metadata['bytes']
    assert hashlib.sha256(content).hexdigest() == metadata['sha256']
    return content


def permit(name, folder):
    """Enforce the robots preflight and require a reviewed policy for each data route."""
    kind, address = RESOURCES[name]
    parts = urlsplit(address)
    assert parts.scheme == 'https' and not parts.username and not parts.password and not parts.fragment
    assert kind in SAFE_KINDS and not SENSITIVE.search(address.encode())
    if kind in {'data', 'head'}:
        if name not in APPROVED:
            raise ValueError('Data request without passing terms.')
        for policy in APPROVED[name]:
            reviewed = verify(policy)
            if policy in GOVINFO_POLICIES:
                if verify(folder / EVIDENCE_DIR / policy.name) != reviewed:
                    raise ValueError('Review the changed policy before a new test.')
    if kind == 'robots':
        assert parts.path == '/robots.txt' and not parts.query
        return
    if parts.netloc == WHITEHOUSE:
        robots = WHITEHOUSE_ROBOTS
    else:
        robots_name = ROBOTS[parts.netloc]
        if (folder / LEDGER).is_file():
            reply = json.loads((folder / LEDGER).read_text())[robots_name]
        else:
            reply = json.loads((folder / REQUEST_DIR / (robots_name + '.json')).read_text())
        assert reply['address'] == RESOURCES[robots_name][1]
        if reply['status'] == 404:
            return
        if reply['status'] != 200 or not reply['content_type'].startswith('text/plain'):
            raise ValueError('No usable robots reply for this host.')
        robots = folder / EVIDENCE_DIR / (robots_name + '.txt')
    text = verify(robots).decode('utf-8-sig')
    parser = RobotFileParser()
    parser.parse(text.splitlines())
    # Also handle the White House wildcard search exclusions literally.
    if not parser.can_fetch(AGENT, address) or (parts.netloc == WHITEHOUSE and parts.query):
        raise ValueError('Path blocked by robots policy.')
    if parser.request_rate(AGENT):
        raise ValueError('Review the request rate before proceeding.')
    if parser.crawl_delay(AGENT):
        time.sleep(parser.crawl_delay(AGENT))


def write_json(path, value):
    """Create a new metadata file without overwriting any evidence."""
    with path.open('x') as output:
        output.write(json.dumps(value, indent=2) + '\n')


def main():
    """Make one request. Save its status even if the route fails."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=sorted(RESOURCES))
    parser.add_argument('--directory', type=Path, required=True)
    args = parser.parse_args()
    name = args.name
    kind, address = RESOURCES[name]
    if (args.directory / LEDGER).exists():
        raise FileExistsError('Keep the original request ledger. Choose a fresh directory.')
    permit(name, args.directory)
    requests = args.directory / REQUEST_DIR
    evidence = args.directory / EVIDENCE_DIR
    requests.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    log = requests / (name + '.json')
    if log.exists():
        raise FileExistsError('Use a fresh directory. Never overwrite a previous reply.')
    method = 'HEAD' if kind == 'head' else 'GET'
    request = Request(address, method=method, headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'})
    try:
        response = build_opener(StopRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        response = error
    with response:
        length = response.headers.get('Content-Length')
        if method != 'HEAD' and length and int(length) > LIMIT:
            raise ValueError('Too large for the access test. Headers only.')
        content = response.read(LIMIT + 1)
        assert len(content) <= LIMIT and (method == 'HEAD' or not length or len(content) == int(length))
        media_type = response.headers.get_content_type()
        meta = dict(address=address, utc=datetime.now(UTC).isoformat(timespec='seconds'), method=method,
                    status=response.status, content_type=response.headers.get('Content-Type'), content_length=length,
                    bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
        if response.headers.get('Location'):
            target = urlsplit(urljoin(address, response.headers['Location']))
            if target.scheme == 'https' and not target.query and not target.username:
                meta['redirect_not_followed'] = target.geturl()
        write_json(log, meta)
        print(json.dumps(meta, indent=2))
        if SENSITIVE.search(content):
            raise ValueError('Sensitive field. Only request metadata retained.')
        if kind == 'data' and response.status == 200:
            expected_type, markers = DATA_SIGNATURES[name]
            assert media_type == expected_type and all(marker in content for marker in markers)
        if kind == 'robots' or (response.status == 200 and kind in {'policy', 'data'}):
            body = evidence / (name + SUFFIX[media_type])
            with body.open('xb') as output:
                output.write(content)
            write_json(Path(str(body) + '.json'), meta)
        if response.status != 200:
            sys.exit(f'HTTP {response.status}. Stopped at recorded reply.')
        if kind == 'data':
            # The evidence file holds the complete reply. Do not print county data.
            return
        if media_type == 'text/html':
            Visible(address).feed(content.decode('utf8', errors='replace'))
        elif kind != 'data' and method != 'HEAD':
            print(content.decode('utf-8-sig'))


if __name__ == '__main__':
    main()
