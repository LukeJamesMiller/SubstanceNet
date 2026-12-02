"""Inspect a named public HUD boundary resource. Do not crawl links or follow redirects."""

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
EARLIER_EVIDENCE = ROOT.parent / 'row_04' / 'evidence'
AGENT = 'SubstanceNet/1.0 (public data access test)'
HEADERS = {'User-Agent': AGENT, 'Accept-Encoding': 'identity'}
LIMIT = 10_000_000
TIMEOUT_SECONDS = 45
ROBOTS = {
    'egis.hud.gov': EVIDENCE / 'egis-robots.txt',
    'hud.maps.arcgis.com': EVIDENCE / 'hud.maps.arcgis.com-robots.txt',
    'files.hudexchange.info': EVIDENCE / 'files.hudexchange.info-robots.txt',
    'www.esri.com': EVIDENCE / 'esri-robots.txt',
    'hub.arcgis.com': EVIDENCE / 'hub.arcgis.com-robots.txt',
    'www.arcgis.com': EVIDENCE / 'www.arcgis.com-robots.txt',
    'hudgis-hud.opendata.arcgis.com': EVIDENCE / 'hudgis-hud.opendata.arcgis.com-robots.txt',
    'services.arcgis.com': EVIDENCE / 'services.arcgis.com-robots.txt',
    'www.hudexchange.info': EVIDENCE / 'exchange-robots.txt',
    'www.hud.gov': EARLIER_EVIDENCE / 'hud-policy-robots.txt',
    'data.hud.gov': EARLIER_EVIDENCE / 'hud-data-robots.txt',
}
EXCHANGE_ROBOTS_REPLY = ROOT / 'requests' / 'exchange-robots.json'
EXCHANGE_HOST = 'www.hudexchange.info'
# The HUD Exchange 404 includes a form-token field. Keep the status, never the HTML.
HTML_FIELD = re.compile(rb"name=[\"'][^\"']*(?:token|password|secret|api[_-]?key)[^\"']*[\"']", re.I)
CATALOGS = {
    'https://www.hud.gov/sites/dfiles/Main/documents/HUDPUBLICDATASET.JSON',
    'https://data.hud.gov/data.json',
}
# The named requests include policy discovery and eight small HUD GIS data queries.
ADDRESSES = json.loads((ROOT / 'requests' / 'resources.json').read_text())
HOSTED_METADATA_HOSTS = {'www.arcgis.com', 'services.arcgis.com', 'hud.maps.arcgis.com',
                         'hub.arcgis.com', 'hudgis-hud.opendata.arcgis.com'}
QUERY_PATH = '/4/query'
HUD_HOST = 'egis.hud.gov'
POLICY_HASH = 'a3c7695daad70e117c64d3522fe4855e1689ccde744e7dbe88258e7cecdf12f8'
HUD_PUBLICATION_STANDARDS = EVIDENCE / 'hud-pub.pdf'
SERVICE_NOTICE = {'cart': EVIDENCE / 'cart-info.txt', 'cpd': EVIDENCE / 'cpd-info.txt'}
POLYGON_TESTS = {'cart-dc': '2016', 'cpd-dc': '2022'}
TEST_AREA = 'DC-500'

HIDDEN = {'script', 'style'}
BOUNDARY_TITLES = {'Continuum of Care (CoC) Areas', 'Continuum of Care (COC) Areas',
                   'Continuum of Care (CoC) GIS Tools', 'CoC GIS Tools',
                   'Continuum of Care (CoC) Grantee Areas'}


class StopAtRedirect(HTTPRedirectHandler):
    """Check the destination and its robots policy before a separate request."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Keep the redirect as the reply to this request."""
        return None


class VisiblePage(HTMLParser):
    """Display public documentation, not scripts, forms or hidden inputs."""

    def __init__(self, address):
        """Resolve relative documentation links against this address."""
        super().__init__()
        self.address = address
        self.skip = False

    def handle_starttag(self, tag, attrs):
        """Show public links without repeating arbitrary query strings."""
        if tag in HIDDEN:
            self.skip = True
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                parts = urlsplit(urljoin(self.address, href))
                if parts.scheme == 'https' and not parts.username and not parts.query:
                    print('LINK', parts.geturl())

    def handle_endtag(self, tag):
        """End a hidden section."""
        if tag in HIDDEN:
            self.skip = False

    def handle_data(self, data):
        """Show visible text nodes."""
        if not self.skip and data.strip():
            print(data.strip())


def check_policy(address):
    """Apply Q-001 to the saved reply for the exact destination host."""
    parts = urlsplit(address)
    robots_path = ROBOTS[parts.netloc]
    if parts.path == '/robots.txt':
        return
    if parts.netloc in HOSTED_METADATA_HOSTS:
        raise ValueError('Hosted ArcGIS access stopped after platform terms review.')
    if parts.netloc == EXCHANGE_HOST:
        reply = json.loads(EXCHANGE_ROBOTS_REPLY.read_text())
        assert reply['address'] == f'https://{parts.netloc}/robots.txt'
        if reply['status'] != 404:
            raise ValueError('Review the new HUD Exchange robots reply.')
        return
    reply = json.loads(Path(str(robots_path) + '.json').read_text())
    policy_bytes = robots_path.read_bytes()
    assert reply['address'] == f'https://{parts.netloc}/robots.txt'
    assert hashlib.sha256(policy_bytes).hexdigest() == reply['sha256']
    if reply['status'] == 404:
        return
    if reply['status'] != 200 or not reply['content_type'].startswith('text/plain'):
        raise ValueError('No readable robots reply. Do not use this host.')
    policy = RobotFileParser()
    policy.parse(policy_bytes.decode('utf-8-sig').splitlines())
    if not policy.can_fetch(AGENT, address):
        raise ValueError('Path disallowed by saved robots policy.')


def show_catalog(body):
    """Inspect only metadata entries naming this product, never their distributions."""
    entries = json.loads(body.decode('utf-8-sig'))['dataset']
    print('Entries:', len(entries))
    for entry in entries:
        if entry['title'] in BOUNDARY_TITLES:
            print(json.dumps(entry, indent=2))


def check_data_route(resource, address):
    """Limit test queries to the reviewed HUD services. Inspect current policies before reuse."""
    parts = urlsplit(address)
    if parts.path.endswith(QUERY_PATH):
        assert parts.netloc == HUD_HOST, 'Only the HUD-operated server passed.'
        assert hashlib.sha256(HUD_PUBLICATION_STANDARDS.read_bytes()).hexdigest() == POLICY_HASH
        service_name = resource.split('-')[0]
        notice = json.loads(SERVICE_NOTICE[service_name].read_text())
        assert notice['licenseInfo'] == '', 'Review the service license before a test.'


def check_query_response(resource, body):
    """Reject API errors, partial inventories and attribute-only replies to polygon tests."""
    payload = json.loads(body)
    assert 'error' not in payload, 'The HUD query returned an API error.'
    assert not payload.get('exceededTransferLimit'), 'Query response truncated.'
    features = payload['features']
    assert features, 'No HUD boundary or inventory records.'
    if resource in POLYGON_TESTS:
        assert len(features) == 1 and payload['geometryType'] == 'esriGeometryPolygon'
        feature = features[0]
        assert feature['attributes']['COCNUM'] == TEST_AREA
        assert feature['attributes']['YEAR'] == POLYGON_TESTS[resource]
        rings = feature['geometry']['rings']
        assert rings and all(len(ring) >= 4 and ring[0] == ring[-1] for ring in rings)
    else:
        assert all('geometry' not in feature for feature in features), 'Expected inventory only.'


def main():
    """Request one approved resource and record its original bytes when requested."""
    addresses = ADDRESSES.copy()
    for host in ROBOTS:
        addresses[host] = f'https://{host}/robots.txt'
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('resource', choices=sorted(addresses))
    parser.add_argument('--save', help='New evidence filename.')
    parser.add_argument('--head', action='store_true')
    arguments = parser.parse_args()
    address = addresses[arguments.resource]
    check_policy(address)
    check_data_route(arguments.resource, address)
    if arguments.save and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', arguments.save):
        parser.error('Use a filename inside evidence.')
    method = 'HEAD' if arguments.head else 'GET'
    request = Request(address, headers=HEADERS, method=method)
    try:
        reply = build_opener(StopAtRedirect()).open(request, timeout=TIMEOUT_SECONDS)
    except HTTPError as error:
        # Inspect the failure status without following a redirect or signing in.
        reply = error
    with reply:
        length = reply.headers.get('Content-Length')
        if length and not arguments.head and int(length) > LIMIT:
            raise ValueError('Request headers only for a body above 10 MB.')
        body = reply.read(LIMIT + 1)
        assert len(body) <= LIMIT
        if length is not None and not arguments.head:
            assert len(body) == int(length)
        metadata = dict(address=address, utc=datetime.now(UTC).isoformat(timespec='seconds'),
                        method=method, status=reply.status, content_type=reply.headers.get('Content-Type'),
                        content_length=length, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
        redirect = reply.headers.get('Location')
        if redirect and not urlsplit(redirect).query and not urlsplit(redirect).username:
            metadata['redirect_not_followed'] = redirect
        print(json.dumps(metadata, indent=2))
        if reply.headers.get_content_type() == 'text/html' and HTML_FIELD.search(body):
            raise SystemExit('HTML contains a sensitive form field. Retain request metadata only.')
        if method == 'GET' and reply.status == 200 and urlsplit(address).path.endswith(QUERY_PATH):
            check_query_response(arguments.resource, body)
        if arguments.save and (reply.status == 200 or address.endswith('/robots.txt')):
            destination = EVIDENCE / arguments.save
            with destination.open('xb') as output:
                output.write(body)
            with Path(str(destination) + '.json').open('x') as output:
                output.write(json.dumps(metadata, indent=2) + '\n')
        if reply.status != 200:
            raise SystemExit(f'HTTP {reply.status}. No further request.')
        if not arguments.head and not urlsplit(address).path.endswith(QUERY_PATH):
            if address in CATALOGS:
                show_catalog(body)
            elif reply.headers.get_content_type() == 'text/html':
                VisiblePage(address).feed(body.decode('utf-8', errors='replace'))
            elif reply.headers.get_content_type() in {'text/plain', 'application/json'}:
                print(body.decode('utf-8-sig'))


if __name__ == '__main__':
    main()
