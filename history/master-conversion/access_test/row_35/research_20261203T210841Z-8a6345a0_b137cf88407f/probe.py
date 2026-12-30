"""Run the bounded row 35 Q-034 tests on documented or candidate BLS paths."""
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'research_20261203T022819Z-35c5d659_1089209081ad'
PRIOR_ROBOTS = ROOT.parent.parent / 'row_34/research_20261203T022819Z-35c5d659_f0b6a9e2fcce/requests.json'
EVIDENCE = ROOT / 'evidence'
RECEIPTS = ROOT / 'requests.json'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
WAIT = 3
TIMEOUT = 12
HOST = 'www.bls.gov'
BASE = 'https://' + HOST
SLICE_DOCS = BASE + '/cew/additional-resources/open-data/csv-data-slices.htm'
HISTORICAL_ARCHIVE_TEMPLATE = BASE + '/cew/data/files/{year}/csv/{year}_qtrly_by_area.zip'
TESTS = [('csv-slice-documentation', 'GET', SLICE_DOCS),
         ('quarterly-by-area-2017', 'HEAD', HISTORICAL_ARCHIVE_TEMPLATE.format(year=2017)),
         ('quarterly-by-area-2025', 'HEAD', HISTORICAL_ARCHIVE_TEMPLATE.format(year=2025))]
PUBLIC_HEADERS = ('Content-Type', 'Content-Length', 'Content-Range', 'Content-Encoding',
                  'Last-Modified', 'Retry-After')


class NoRedirect(HTTPRedirectHandler):
    """Stop before moving to a location with unverified robots or credentials."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Do not follow any redirected request automatically."""
        return None


def load_screen():
    """Reuse the prior row 35 evidence scanner without creating a bytecode cache."""
    import sys
    sys.dont_write_bytecode = True
    specification = importlib.util.spec_from_file_location('prior_screen', PRIOR / 'screen.py')
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def request(label, method, address, screen):
    """Make one checked request and preserve the response or explicit failure."""
    assert urlsplit(address).hostname == HOST
    receipt = {'label': label, 'method': method, 'url': address,
               'requested_at_utc': datetime.now(timezone.utc).isoformat()}
    opener = build_opener(NoRedirect())
    request_object = Request(address, method=method, headers={'User-Agent': USER_AGENT})
    try:
        try:
            response = opener.open(request_object, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.code
            receipt['headers'] = {name: response.headers[name] for name in PUBLIC_HEADERS
                                  if response.headers.get(name) is not None}
            if method == 'HEAD' or 300 <= response.code < 400:
                return receipt
            body = response.read(MAX_BYTES + 1)
    except (URLError, TimeoutError, OSError) as error:
        receipt['error_type'] = type(error).__name__
        if isinstance(error, URLError):
            receipt['reason_type'] = type(error.reason).__name__
        return receipt
    if len(body) > MAX_BYTES:
        receipt['error_type'] = 'Response exceeded evidence limit; no body retained'
        return receipt
    public_body = body
    filename = label + '.body'
    matches = screen.credential_values(body)
    if matches:
        quarantine = Path(tempfile.mkdtemp(prefix='row35-website-', dir=Path.home()))
        quarantine.chmod(0o700)
        original = quarantine / filename
        original.write_bytes(body)
        original.chmod(0o600)
        public_body, redaction_count = screen.redact(body, matches)
        receipt['redaction'] = {'original_bytes': len(body), 'original_sha256': screen.sha256(body),
                                'count': redaction_count, 'method': 'exact credential replacement'}
        filename = label + '.sanitized.body'
    path = EVIDENCE / filename
    path.write_bytes(public_body)
    receipt.update(path=str(path.relative_to(ROOT)), bytes=len(public_body),
                   sha256=screen.sha256(public_body))
    return receipt


def main():
    """Check reused approvals and robots evidence, then execute only new probes."""
    screen = load_screen()
    catalog = (PRIOR / 'evidence/catalog-bls.sanitized.body').read_bytes()
    assert screen.sha256(catalog) == '7d18ff24277257cc8a9fb99d5c9be8850ed001f381c16531c21900c574647d32'
    assert b'https://creativecommons.org/publicdomain/zero/1.0/' in catalog
    robots = (PRIOR_ROBOTS.parent / 'evidence/www-robots.body').read_bytes()
    assert screen.sha256(robots) == '3ce85d400f07b32f49d3a06b30572df99eb3ecd427f3cabe58aae2477baab0a1'
    assert '403' in PRIOR_ROBOTS.read_text()
    EVIDENCE.mkdir(exist_ok=True)
    assert not RECEIPTS.exists(), 'Do not repeat these probes without a new reason'
    receipts = []
    for label, method, address in TESTS:
        if receipts:
            time.sleep(WAIT)
        receipt = request(label, method, address, screen)
        receipts.append(receipt)
        RECEIPTS.write_text(json.dumps(receipts, indent=2) + '\n')
        print(label, receipt.get('status', receipt.get('error_type')), flush=True)
        if receipt.get('status') in (429, 503):
            break


if __name__ == '__main__':
    main()
