"""Acquire bounded FHWA National Highway System evidence without automatic redirects or secret persistence."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import time
from urllib import error, request, robotparser
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
LOG = ROOT / 'requests.json'
LIMIT = 10_000_000
TIMEOUT = 12
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
SENSITIVE = re.compile(rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----', re.I)
RESPONSE_HEADERS = {'content-type', 'content-length', 'location', 'last-modified', 'server', 'content-disposition', 'retry-after'}


class NoRedirect(request.HTTPRedirectHandler):
    """Record original responses rather than automatically following redirects."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Return no redirect request."""
        return None


def attempt(records, name, method, url, role):
    """Check robots and preserve response bytes and provenance when safe."""
    if SENSITIVE.search(url.encode()):
        raise ValueError('Sensitive pattern in proposed URL')
    parsed = urlsplit(url)
    robots_url = f'{parsed.scheme}://{parsed.netloc}/robots.txt'
    if role != 'robots':
        robots = [entry for entry in records if entry['url'] == robots_url]
        if not robots:
            raise ValueError(f'No robots evidence: {robots_url}')
        latest = robots[-1]
        status = latest.get('status', 0)
        if not (200 <= status < 300 or 400 <= status < 500):
            raise ValueError(f'Unresolved robots response: {robots_url}')
        if 200 <= status < 300:
            rules = robotparser.RobotFileParser(robots_url)
            # Blank lines and comments may appear inside a group under RFC 9309.
            directives = (ROOT / latest['body']).read_text(errors='replace').splitlines()
            rules.parse([line for line in directives if line.strip() and not line.lstrip().startswith('#')])
            if not rules.can_fetch(USER_AGENT, url):
                raise ValueError(f'Robots disallows {url}')
            if rules.request_rate(USER_AGENT):
                raise ValueError('Review published robots request rate before requesting')
            delay = rules.crawl_delay(USER_AGENT)
            if delay:
                time.sleep(delay)
    if role == 'data':
        # Data requires the explicit set of terms reviewed for the tested host.
        gate = json.loads((ROOT / 'data_terms.json').read_text())
        required = set(gate.get(parsed.netloc, []))
        available = {entry['name'] for entry in records if entry['role'] in {'terms', 'documentation'} and entry.get('status') == 200 and entry.get('body')}
        if not required or not required <= available:
            raise ValueError('Reviewed data terms are required for this host')
    target = request.Request(url, method=method, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    entry = {'name': name, 'role': role, 'method': method, 'url': url, 'time_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        try:
            response = request.build_opener(NoRedirect()).open(target, timeout=TIMEOUT)
        except error.HTTPError as failure:
            response = failure
        with response:
            entry['status'] = response.code
            entry['headers'] = {}
            for header, value in response.headers.items():
                if header.lower() not in RESPONSE_HEADERS:
                    continue
                if SENSITIVE.search(value.encode()):
                    entry['headers'][header.lower()] = '[withheld: sensitive pattern]'
                else:
                    entry['headers'][header.lower()] = value
            content_length = response.headers.get('Content-Length', '')
            if method == 'HEAD':
                return
            if content_length.isdigit() and int(content_length) > LIMIT:
                entry['error'] = 'Advertised size exceeds cap; body not read'
                return
            body = response.read(LIMIT + 1)
            entry['bytes'] = len(body)
            if len(body) > LIMIT:
                entry['error'] = 'Size cap exceeded; body not saved'
                return
            entry['sha256'] = hashlib.sha256(body).hexdigest()
            matches = len(SENSITIVE.findall(body))
            if matches:
                entry['error'] = f'{matches} sensitive-pattern matches; body not saved'
                return
            entry['body'] = name + '.response'
            (ROOT / entry['body']).write_bytes(body)
    except (error.URLError, TimeoutError, OSError) as failure:
        entry['error'] = type(failure).__name__ + ': ' + str(failure.reason if isinstance(failure, error.URLError) else failure)
    finally:
        records.append(entry)
        LOG.write_text(json.dumps(records, indent=2) + '\n')
        print(name, entry.get('status'), entry.get('bytes'), entry.get('error', ''), flush=True)


def main():
    """Run exactly one request with a caller-supplied evidence label."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('method', choices=('GET', 'HEAD'))
    parser.add_argument('url')
    parser.add_argument('role', choices=('robots', 'documentation', 'terms', 'data'))
    args = parser.parse_args()
    records = json.loads(LOG.read_text()) if LOG.exists() else []
    if any(entry['name'] == args.name for entry in records):
        raise ValueError('Use a unique evidence label')
    attempt(records, args.name, args.method, args.url, args.role)


if __name__ == '__main__':
    main()
