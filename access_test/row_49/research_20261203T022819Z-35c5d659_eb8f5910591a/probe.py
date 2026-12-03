"""Run bounded, signed-out USDA Rural-Urban Continuum Codes access checks."""

import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
SITE = 'https://www.ers.usda.gov'
PARENT = 'https://www.usda.gov'
CATALOG = 'https://catalog.data.gov'
SEARCH = 'https://search.ers.usda.gov'
PROGRAM = SITE + '/data-products/rural-urban-continuum-codes'
LIMIT = 10_000_000
MAX_REQUESTS = 24
CATALOG_DELAY = 10
ROBOTS_RECORDS = {'www.ers.usda.gov': 'robots', 'www.usda.gov': 'usda-robots',
                  'catalog.data.gov': 'catalog-robots', 'search.ers.usda.gov': 'search-robots'}
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
SECRET_PATTERNS = [
    rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}',
    rb'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}',
    rb'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b',
    rb'\b(?:gh[pousr]_|github_pat_|AIza)[A-Za-z0-9_-]{20,}',
    rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',
]
JOBS = {
    'robots': (SITE + '/robots.txt', 'GET'),
    'usda-robots': (PARENT + '/robots.txt', 'GET'),
    'program': (PROGRAM, 'GET'),
    'documentation': (PROGRAM + '/documentation', 'GET'),
    'ers-policy': (SITE + '/about-ers/policies-and-links', 'GET'),
    'usda-policy': (PARENT + '/policies-and-links', 'GET'),
}



class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Stop redirects so the target gets independent robots and authorization review."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def credential_matches(content):
    """Count configured credential signatures without exposing values."""
    return sum(len(re.findall(pattern, content)) for pattern in SECRET_PATTERNS)


def check_documented_host_rules(address):
    """Apply the specific reviewed robots replies and the catalog delay."""
    parsed = urllib.parse.urlsplit(address)
    if parsed.path == '/robots.txt':
        return
    robots = ROBOTS_RECORDS[parsed.netloc]
    rules = json.loads((EVIDENCE / (robots + '.json')).read_text())
    assert (rules['status'] is not None and 200 <= rules['status'] < 300) or (
        rules['status'] is not None and 400 <= rules['status'] < 500
    ), 'Verify robots before issuing a request'
    if parsed.netloc == 'www.ers.usda.gov':
        assert not parsed.path.startswith(('/core/', '/profiles/', '/README.md', '/web.config'))
    if parsed.netloc == 'catalog.data.gov':
        prior = []
        for path in EVIDENCE.glob('*.json'):
            entry = json.loads(path.read_text())
            if urllib.parse.urlsplit(entry['request']).netloc == parsed.netloc:
                prior.append(datetime.datetime.fromisoformat(entry['retrieved_utc']))
        elapsed = (datetime.datetime.now(datetime.timezone.utc) - max(prior)).total_seconds()
        time.sleep(max(0, CATALOG_DELAY - elapsed))


def fetch(name, address, method):
    """Make one request and record its immutable response or technical failure."""
    parsed_address = urllib.parse.urlsplit(address)
    allowed_hosts = {urllib.parse.urlsplit(host).netloc for host in (SITE, PARENT, CATALOG, SEARCH)}
    assert parsed_address.scheme == 'https' and parsed_address.netloc in allowed_hosts
    assert not credential_matches(address.encode()) and not parsed_address.fragment
    assert re.fullmatch(r'[a-z0-9_-]+', name)
    metadata_path = EVIDENCE / (name + '.json')
    assert not metadata_path.exists(), 'Do not overwrite or repeat requests'
    assert len(list(EVIDENCE.glob('*.json'))) < MAX_REQUESTS
    check_documented_host_rules(address)
    metadata = {
        'request': address,
        'method': method,
        'retrieved_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'status': None,
        'headers': {},
        'bytes': None,
        'sha256': None,
        'body': None,
    }
    request = urllib.request.Request(address, headers={'User-Agent': AGENT}, method=method)
    opener = urllib.request.build_opener(NoRedirect)
    try:
        try:
            response = opener.open(request, timeout=20)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            metadata['status'] = response.status
            for header in ('Content-Type', 'Content-Length', 'Last-Modified', 'Location', 'Content-Range'):
                value = response.headers.get(header)
                if value is not None and not credential_matches(value.encode()):
                    metadata['headers'][header] = value
            if method == 'GET':
                declared = response.headers.get('Content-Length', '')
                if declared.isdecimal() and int(declared) > LIMIT:
                    raise ValueError('Response advertised above cap; not read')
                content = response.read(LIMIT + 1)
                if len(content) > LIMIT:
                    raise ValueError('Response exceeded cap; not saved')
                matches = credential_matches(content)
                if matches:
                    raise ValueError(f'Credential signature found ({matches}); body not retained')
                response_path = EVIDENCE / (name + '.body')
                response_path.write_bytes(content)
                metadata['bytes'] = len(content)
                metadata['sha256'] = hashlib.sha256(content).hexdigest()
                metadata['body'] = response_path.name
    except (ValueError, OSError) as error:
        metadata['error'] = type(error).__name__
        if isinstance(error, ValueError):
            metadata['error'] = str(error)
    metadata_path.write_text(json.dumps(metadata, indent=2) + '\n')
    print(name, metadata['status'], metadata['bytes'], metadata.get('error', ''), flush=True)
    time.sleep(1)


def main():
    """Run configured documentation probes or one explicitly named request."""
    EVIDENCE.mkdir(exist_ok=True)
    if len(sys.argv) == 4:
        name, method, address = sys.argv[1:]
        assert method in {'GET', 'HEAD'}
        fetch(name, address, method)
        return
    for name in sys.argv[1:]:
        address, method = JOBS[name]
        fetch(name, address, method)


if __name__ == '__main__':
    main()
