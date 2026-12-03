"""Retrieve bounded official BLS access-test evidence and retain provenance."""
import datetime
import hashlib
import json
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
import urllib.robotparser

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.json'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
TIMEOUT = 20
TOKEN = re.compile(rb'(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{8,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:[A-Z0-9]+ )?PRIVATE KEY-----')
TARGETS = {
    'www-robots': ('GET', 'https://www.bls.gov/robots.txt', 'robots'),
    'download-robots': ('GET', 'https://download.bls.gov/robots.txt', 'robots'),
    'api-robots': ('GET', 'https://api.bls.gov/robots.txt', 'robots'),
    'data-robots': ('GET', 'https://data.bls.gov/robots.txt', 'robots'),
    'copyright': ('GET', 'https://www.bls.gov/bls/linksite.htm', 'terms'),
    'program': ('GET', 'https://www.bls.gov/lau/', 'documentation'),
    'api-terms': ('GET', 'https://www.bls.gov/developers/termsOfService.htm', 'terms'),
    'api-faq': ('GET', 'https://www.bls.gov/developers/api_faqs.htm', 'documentation'),
    'bulk-index': ('GET', 'https://download.bls.gov/pub/time.series/la/', 'documentation'),
    'bulk-readme': ('GET', 'https://download.bls.gov/pub/time.series/la/la.txt', 'documentation'),
    'faq': ('GET', 'https://www.bls.gov/lau/laufaq.htm', 'documentation'),
    'methodology': ('GET', 'https://www.bls.gov/opub/hom/lau/home.htm', 'documentation'),
    'dol-robots': ('GET', 'https://www.dol.gov/robots.txt', 'robots'),
    'catalog-robots': ('GET', 'https://catalog.data.gov/robots.txt', 'robots'),
    'dol-copyright': ('GET', 'https://www.dol.gov/general/aboutdol/copyright', 'terms'),
    'dol-disclaim': ('GET', 'https://www.dol.gov/general/aboutdol/disclaim', 'terms'),
    'dol-catalog': ('GET', 'https://www.dol.gov/data.json', 'documentation'),
    'federal-catalog': ('GET', 'https://catalog.data.gov/api/3/action/package_search?q=%22Local%20Area%20Unemployment%20Statistics%22&rows=20', 'documentation'),
    'federal-catalog-product': ('GET', 'https://catalog.data.gov/dataset/local-area-unemployment-statistics', 'documentation'),
    'search-robots': ('GET', 'https://search.usa.gov/robots.txt', 'robots'),
    'bls-federal-search': ('GET', 'https://search.usa.gov/search?affiliate=bls&query=Local+Area+Unemployment+Statistics+county', 'documentation'),
    'usage-policy': ('GET', 'https://www.bls.gov/bls/pss.htm', 'terms'),
    'county-current-head': ('HEAD', 'https://www.bls.gov/web/metro/laucntycur14.txt', 'data'),
    'county-bulk-head': ('HEAD', 'https://download.bls.gov/pub/time.series/la/la.data.64.County', 'data'),
}

class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Require a separate robots check before following any redirect."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(name, targets):
    """Check the recorded robots policy, then retrieve one bounded response."""
    if any(entry['name'] == name for entry in targets):
        raise ValueError(f'Request already attempted: {name}')
    method, url, kind = TARGETS[name]
    host = urllib.parse.urlsplit(url).netloc
    if kind != 'robots':
        robots_url = f'https://{host}/robots.txt'
        robot_reply = next(entry for entry in targets if entry['url'] == robots_url)
        robot_status = robot_reply.get('status', 0)
        if robot_status == 200:
            parser = urllib.robotparser.RobotFileParser()
            parser.parse((ROOT / robot_reply['path']).read_text(errors='replace').splitlines())
            if not parser.can_fetch(AGENT, url):
                raise ValueError(f'Robots rules disallow {name}')
        elif not 400 <= robot_status <= 499:
            raise ValueError(f'Robots reply requires review before {name}: {robot_status}')
    requested = datetime.datetime.now(datetime.timezone.utc).isoformat()
    entry = {'name': name, 'method': method, 'url': url, 'requested_at': requested, 'kind': kind}
    request = urllib.request.Request(url, method=method, headers={'User-Agent': AGENT})
    opener = urllib.request.build_opener(NoRedirect)
    try:
        try:
            response = opener.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            entry['status'] = response.code
            entry['headers'] = {header: response.headers[header] for header in (
                'Content-Length', 'Content-Type', 'Last-Modified', 'Retry-After', 'Content-Range', 'Location',
            ) if response.headers[header] and not TOKEN.search(response.headers[header].encode())}
            if method != 'HEAD':
                if int(response.headers.get('Content-Length', '0')) > LIMIT:
                    raise ValueError('Advertised size exceeds limit; body not read')
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    raise ValueError('Response exceeds limit; body not saved')
                if TOKEN.search(body):
                    raise ValueError('Possible embedded credential; response not saved')
                path = Path('evidence') / f'{name}.body'
                (ROOT / path).write_bytes(body)
                entry.update(path=str(path), size=len(body), sha256=hashlib.sha256(body).hexdigest())
    except (OSError, ValueError) as error:
        entry['error'] = type(error).__name__ + ': ' + str(error)
    targets.append(entry)
    LOG.write_text(json.dumps(targets, indent=2) + '\n')
    print(name, entry.get('status'), entry.get('size'), entry.get('headers'), entry.get('error'))


def main():
    """Run only the named requests and preserve each result immediately."""
    targets = json.loads(LOG.read_text()) if LOG.exists() else []
    for name in sys.argv[1:]:
        fetch(name, targets)


if __name__ == '__main__':
    main()
