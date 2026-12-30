"""Retrieve bounded official BLS access-test evidence and retain provenance."""
import datetime
import hashlib
import json
from pathlib import Path
import sys
import time
import tempfile
from screen import credential_values, redact
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

ROOT = Path(__file__).resolve().parent
LOG = ROOT / 'requests.json'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
LIMIT = 10_000_000
TIMEOUT = 20
PRIOR = ROOT.parents[1] / "row_34" / "research_20261203T022819Z-35c5d659_f0b6a9e2fcce"
TARGETS = {
    'catalog-web-search': ('GET', 'https://catalog.data.gov/?q=Quarterly%20Census%20of%20Employment%20and%20Wages', 'documentation'),
    'dol-api-doc': ('GET', 'https://www.dol.gov/agencies/oasam/data/DOL-API', 'documentation'),
    'dol-data-search': ('GET', 'https://www.dol.gov/agencies/oasam/data/data-catalog', 'documentation'),
    'beta-bls-robots': ('GET', 'https://beta.bls.gov/robots.txt', 'robots'),
    'catalog-bls': ('GET', 'https://catalog.data.gov/dataset/quarterly-census-employment-and-wage-qcew', 'documentation'),
    'product-data': ('GET', 'https://www.bls.gov/cew/data', 'documentation'),
    'release-archive': ('GET', 'https://www.bls.gov/bls/news-release/cewqtr.htm', 'documentation'),
    'catalog': ('GET', 'https://catalog.data.gov/dataset/quarterly-census-of-employment-and-wages', 'documentation'),
    'program': ('GET', 'https://www.bls.gov/cew/', 'documentation'),
    'open-data': ('GET', 'https://www.bls.gov/cew/additional-resources/open-data/home.htm', 'documentation'),
    'download-index': ('GET', 'https://www.bls.gov/cew/downloadable-data-files.htm', 'documentation'),
    'handbook': ('GET', 'https://www.bls.gov/opub/hom/cew/home.htm', 'documentation'),
    'layout': ('GET', 'https://www.bls.gov/cew/about-data/data-files-guide.htm', 'documentation'),
    'schedule': ('GET', 'https://www.bls.gov/schedule/news_release/qcew.htm', 'documentation'),
    'latest': ('GET', 'https://www.bls.gov/news.release/cewqtr.htm', 'documentation'),
    'en-directory': ('GET', 'https://download.bls.gov/pub/time.series/en/', 'documentation'),
    'en-layout': ('GET', 'https://download.bls.gov/pub/time.series/en/en.txt', 'documentation'),
    'catalog-api-robots': ('GET', 'https://api.gsa.gov/robots.txt', 'robots'),
    'catalog-search': ('GET', 'https://api.gsa.gov/technology/datagov/v4/datasets?q=Quarterly%20Census%20of%20Employment%20and%20Wages', 'documentation'),
    'catalog-alternate': ('GET', 'https://catalog.data.gov/dataset/quarterly-census-of-employment-and-wages-qcew', 'documentation'),
    'national-zip': ('HEAD', 'https://www.bls.gov/cew/data/files/2025/csv/2025_qtrly_singlefile.zip', 'data'),
    'en-data': ('HEAD', 'https://download.bls.gov/pub/time.series/en/en.data.1.AllData', 'data'),
}
# Reuse the earlier interpretations of all known hosts; check new hosts separately.
# The QCEW dataset and BLS data distribution are licensed CC0 in the BLS catalog entry.
APPROVED_DATA = {'national-zip', 'en-data'}
CRAWL_INTERVAL_SECONDS = 10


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
    if kind == 'data' and name not in APPROVED_DATA:
        raise ValueError(f'Read and pass the terms before {name}')
    if kind != 'robots':
        robots_url = f'https://{host}/robots.txt'
        prior = json.loads((PRIOR / 'requests.json').read_text())
        robot_reply = next(entry for entry in targets + prior if entry['url'] == robots_url)
        robot_status = robot_reply.get('status', 0)
        if robot_status == 200:
            parser = urllib.robotparser.RobotFileParser()
            origin = ROOT if robot_reply in targets else PRIOR
            parser.parse((origin / robot_reply['path']).read_text(errors='replace').splitlines())
            if not parser.can_fetch(AGENT, url):
                raise ValueError(f'Robots rules disallow {name}')
        elif not 400 <= robot_status <= 499:
            raise ValueError(f'Robots reply requires review before {name}: {robot_status}')
    if host == 'catalog.data.gov':
        for entry in reversed(targets):
            if urllib.parse.urlsplit(entry['url']).netloc == host:
                age = datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(entry['requested_at'])
                time.sleep(max(0, CRAWL_INTERVAL_SECONDS - age.total_seconds()))
                break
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
            ) if response.headers[header] and not credential_values(response.headers[header].encode())
                and not (header == 'Location' and urllib.parse.urlsplit(response.headers[header]).query)}
            if method != 'HEAD':
                if int(response.headers.get('Content-Length', '0')) > LIMIT:
                    raise ValueError('Advertised size exceeds limit; body not read')
                body = response.read(LIMIT + 1)
                if len(body) > LIMIT:
                    raise ValueError('Response exceeds limit; body not saved')
                entry.update(size=len(body), sha256=hashlib.sha256(body).hexdigest())
                matches = credential_values(body)
                if matches:
                    private_dir = Path(tempfile.mkdtemp(prefix='substancenet-row35-quarantine-', dir=Path.home()))
                    assert private_dir.stat().st_mode & 0o077 == 0
                    private_path = private_dir / (name + '.original')
                    private_path.touch(mode=0o600, exist_ok=False)
                    private_path.write_bytes(body)
                    if kind == 'data':
                        entry.update(quarantine=private_dir.name, error='Credential detected; no numerical evidence exported')
                        raise ValueError(entry['error'])
                    sanitized, count = redact(body, matches)
                    path = Path('evidence') / f'{name}.sanitized.body'
                    (ROOT / path).write_bytes(sanitized)
                    entry.update(quarantine=private_dir.name, redaction_count=count,
                                 redaction_method='Replace every occurrence of detected incidental credential values only.',
                                 sanitized_size=len(sanitized), sanitized_sha256=hashlib.sha256(sanitized).hexdigest(),
                                 sanitized_path=str(path))
                else:
                    path = Path('evidence') / f'{name}.body'
                    (ROOT / path).write_bytes(body)
                    entry['path'] = str(path)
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
