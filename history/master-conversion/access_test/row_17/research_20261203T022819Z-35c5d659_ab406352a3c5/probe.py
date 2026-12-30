"""Run bounded CMS Medicaid access checks against allowlisted official routes."""

import argparse
import hashlib
import json
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener

from access_test.row_09.probe import AGENT, HEADERS, LIMIT, NoRedirect
from access_test.row_10.probe import check_robots, reviewed_body, sensitive, write_new
from access_test.row_16.probe import RESOURCES as PRIOR_RESOURCES, REUSE_STATEMENT, NON_ENDORSEMENT

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parents[1] / 'row_16'
CMS = 'https://data.cms.gov'
API = CMS + '/data-api/v1'
DATED_ID = 'd590fa00-5d4e-4220-a1ba-e3bc9fd7d547'
LATEST_ID = 'c37ebe6d-f54f-4d7d-861f-fefe345554e6'
PRODUCT_TITLE = 'Medicaid Opioid Prescribing Rates - by Geography'
PRODUCT_PATH = '/summary-statistics-on-use-and-payments/medicare-medicaid-opioid-prescribing-rates/medicaid-opioid-prescribing-rates-by-geography'
METHOD_PAGE = CMS + '/resources/medicaid-opioid-prescribing-rates-by-geography-methodology'
DICTIONARY_PAGE = CMS + '/resources/medicaid-opioid-prescribing-rates-by-geography-data-dictionary-0'
DATA = f'{API}/dataset/{DATED_ID}/data'
CSV = CMS + '/sites/default/files/2026-06/c92a8cf8-2b55-43d2-a135-82e46dce3196/OMT_MDCD_RY26_P02_V10_YTD24_GEO.csv'
RULES = {'data.cms.gov': 'data-robots-final'}
MAPBOX_PATTERN = re.compile(rb'(?i)\b(?:sk|pk|tk)\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}(?![A-Za-z0-9_-])')
REDACTION = b'[REDACTED MAPBOX CREDENTIAL]'
TIMEOUT_SECONDS = 22


def request_plan():
    """Keep the release discovery, data queries and other documentation addresses explicit."""
    plan = {
        'resources': ('GET', f'{API}/dataset-resources/{DATED_ID}'),
        'latest-resources': ('GET', f'{API}/dataset-resources/{LATEST_ID}'),
        'dictionary': ('GET', f'{API}/dataset/{DATED_ID}/dictionary'),
        'method-page': ('GET', METHOD_PAGE),
        'dictionary-page': ('GET', DICTIONARY_PAGE),
        'product': ('GET', CMS + PRODUCT_PATH),
        'product-api-guide': ('GET', CMS + PRODUCT_PATH + '/api-docs'),
        'csv-headers': ('HEAD', CSV),
    }
    extra = ROOT / 'additional_routes.json'
    if extra.exists():
        plan.update(json.loads(extra.read_bytes()))
    return plan


def verify_terms():
    """Verify that the Medicaid entry, not merely a neighboring CMS product, has the cited license."""
    catalog = json.loads(reviewed_body(PRIOR, 'legacy-catalog', PRIOR_RESOURCES))
    entries = [entry for entry in catalog['dataset'] if entry['title'] == PRODUCT_TITLE]
    assert len(entries) == 1
    entry = entries[0]
    assert entry['accessLevel'] == 'public' and entry['accessRights'] == 'Open'
    assert entry['publisher']['name'] == 'Centers for Medicare & Medicaid Services'
    assert entry['license'] == PRIOR_RESOURCES['works-policy'][1]
    assert PRIOR_RESOURCES['works-current'][1].encode() in reviewed_body(PRIOR, 'works-policy', PRIOR_RESOURCES)
    assert NON_ENDORSEMENT in reviewed_body(PRIOR, 'works-current', PRIOR_RESOURCES)
    assert REUSE_STATEMENT in reviewed_body(PRIOR, 'api-faq', PRIOR_RESOURCES)
    assert entry['landingPage'] == CMS + PRODUCT_PATH
    assert {item.get('downloadURL') for item in entry['distribution']} == {None, CSV}
    assert {item.get('accessURL') for item in entry['distribution']} == {None, DATA, f'{API}/dataset/{LATEST_ID}/data'}
    return entry


def bounded_response(method, address, metadata):
    """Record HTTP and connection outcomes without following redirects or buffering oversized content."""
    request = Request(address, method=method, headers=HEADERS)
    try:
        response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        response = error
    except (TimeoutError, URLError) as error:
        metadata['error'] = type(error).__name__
        return None
    with response:
        length = response.headers.get('Content-Length')
        metadata.update(status=response.status, content_length=length, content_type=response.headers.get('Content-Type'))
        location = response.headers.get('Location')
        if location:
            target = urlsplit(urljoin(address, location))
            if target.scheme == 'https' and not target.username and not target.query and not sensitive(target.geturl().encode()):
                if not MAPBOX_PATTERN.search(target.geturl().encode()):
                    metadata['redirect_not_followed'] = target.geturl()
        if method == 'HEAD':
            return b''
        if length and int(length) > LIMIT:
            metadata['error'] = 'Advertised response exceeds access-test limit.'
            return None
        try:
            content = response.read(LIMIT + 1)
        except (TimeoutError, OSError) as error:
            metadata['error'] = type(error).__name__
            return None
        if len(content) > LIMIT or (length and len(content) != int(length)):
            metadata['error'] = 'Response failed the size or Content-Length check.'
            return None
        return content


def preserve_body(content, identifier, metadata):
    """Quarantine incidental credentials and save only screened public evidence."""
    metadata.update(bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
    if metadata['method'] == 'HEAD':
        return
    sanitized, count = MAPBOX_PATTERN.subn(REDACTION, content)
    guarded = sensitive(sanitized)
    if count or guarded:
        private_dir = Path(tempfile.mkdtemp(prefix='substancenet-row17-quarantine-', dir=Path.home()))
        write_new(private_dir / 'original', content)
        metadata['quarantine'] = private_dir.name
        metadata['redaction_count'] = count
    if guarded:
        metadata['error'] = 'Other credential-like content withheld in private quarantine.'
        return
    suffix = '.sanitized.txt' if count else '.txt'
    public_path = ROOT / 'evidence' / (identifier + suffix)
    write_new(public_path, sanitized)
    metadata['body_saved'] = True
    metadata['body_path'] = str(public_path.relative_to(ROOT))
    if count:
        metadata.update(sanitized_sha256=hashlib.sha256(sanitized).hexdigest(),
                        sanitized_bytes=len(sanitized), redaction_method='Replace matched incidental Mapbox credential values only.')


def probe(identifier, method, address):
    """Verify terms and recorded robots rules before issuing a single request."""
    verify_terms()
    assert address.startswith(CMS + '/') and not sensitive(address.encode()) and not MAPBOX_PATTERN.search(address.encode())
    redirect = json.loads((PRIOR / 'requests/data-robots.json').read_bytes())
    assert redirect['status'] == 302 and redirect['redirect_not_followed'] == PRIOR_RESOURCES['data-robots-final'][1]
    check_robots(PRIOR, address, RULES, PRIOR_RESOURCES)
    request_path = ROOT / 'requests' / (identifier + '.json')
    assert not request_path.exists(), 'Do not re-probe a recorded route.'
    metadata = dict(method=method, address=address, user_agent=AGENT, utc=datetime.now(UTC).isoformat(timespec='seconds'), body_saved=False)
    content = bounded_response(method, address, metadata)
    if content is not None:
        preserve_body(content, identifier, metadata)
    encoded = (json.dumps(metadata, indent=2) + '\n').encode()
    assert not sensitive(encoded) and not MAPBOX_PATTERN.search(encoded)
    write_new(request_path, encoded)
    print(identifier, metadata.get('status'), metadata.get('bytes'), metadata.get('error', ''), flush=True)


def main():
    """Run the selected requests serially with the host's 10-second delay."""
    plan = request_plan()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('selected', nargs='+', choices=sorted(plan))
    arguments = parser.parse_args()
    for identifier in arguments.selected:
        probe(identifier, *plan[identifier])


if __name__ == '__main__':
    main()
