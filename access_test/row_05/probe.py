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
ADDRESSES = {
    'cart-webmaps': 'https://egis.hud.gov/arcgis/rest/services/cart/WebMaps/MapServer?f=pjson',
    'cpd-other': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_oshc/MapServer?f=pjson',
    'cart-zz': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=YEAR%3D%272022%27+AND+STUSAB%3D%27ZZ%27&outFields=COCNUM%2CCOCNAME&returnDistinctValues=true&returnGeometry=false&f=json',
    'cart-vintages': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=1%3D1&groupByFieldsForStatistics=YEAR%2CVINTAGE_DATE&outStatistics=%5B%7B%22statisticType%22%3A%22count%22%2C%22onStatisticField%22%3A%22OBJECTID%22%2C%22outStatisticFieldName%22%3A%22FEATURES%22%7D%5D&returnGeometry=false&f=json',
    'cpd-dc': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4/query?where=COCNUM%3D%27DC-500%27+AND+YEAR%3D%272022%27&outFields=%2A&returnGeometry=true&resultRecordCount=1&f=json',
    'cart-states': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=YEAR%3D%272022%27&outFields=STUSAB&returnDistinctValues=true&returnGeometry=false&f=json',
    'cart-counts': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=1%3D1&groupByFieldsForStatistics=YEAR&outStatistics=%5B%7B%22statisticType%22%3A%22count%22%2C%22onStatisticField%22%3A%22OBJECTID%22%2C%22outStatisticFieldName%22%3A%22FEATURES%22%7D%5D&returnGeometry=false&f=json',
    'cart-dc': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=COCNUM%3D%27DC-500%27+AND+YEAR%3D%272016%27&outFields=%2A&returnGeometry=true&resultRecordCount=1&f=json',
    'cpd-years': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4/query?where=1%3D1&outFields=YEAR&returnDistinctValues=true&returnGeometry=false&f=pjson',
    'cart-years': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/query?where=1%3D1&outFields=YEAR&returnDistinctValues=true&returnGeometry=false&f=pjson',
    'cart-home': 'https://egis.hud.gov/cart/',
    'hud-govern': 'https://www.hud.gov/sites/documents/webpoliciesmgmtstructure.pdf',
    'hud-pub': 'https://www.hud.gov/sites/documents/webpubstandards.pdf',
    'cart-metadata-srv': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/info/metadata',
    'cart-metadata': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4/metadata',
    'cpd-metadata-srv': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/info/metadata',
    'cpd-metadata': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4/metadata',
    'cart-info': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/info/iteminfo?f=pjson',
    'cart-layer': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer/4?f=pjson',
    'cpd-info': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/info/iteminfo?f=pjson',
    'cpd-layer': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer/4?f=pjson',
    'cart-map': 'https://egis.hud.gov/arcgis/rest/services/cart/CARTMapService/MapServer?f=pjson',
    'grantees': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps/Grantees_cpd/MapServer?f=pjson',
    'cpd-home': 'https://egis.hud.gov/cpdmaps/',
    'cart-index': 'https://egis.hud.gov/arcgis/rest/services/cart?f=pjson',
    'cpdmaps-index': 'https://egis.hud.gov/arcgis/rest/services/cpdmaps?f=pjson',
    'opendata-index': 'https://egis.hud.gov/arcgis/rest/services/opendata?f=pjson',
    'cpdmaps': 'https://egis.hud.gov/cpdmaps',
    'egis-index': 'https://egis.hud.gov/arcgis/rest/services?f=pjson',
    'hud-index': 'https://www.hud.gov/siteindex',
    'exchange-general': 'https://www.hudexchange.info/programs/coc/coc-program-reports-program-data-and-program-rents/',
    'exchange-gis-by-year': 'https://www.hudexchange.info/programs/coc/gis-tools/coc-gis-tools-by-year/',
    'hudexchange-move': 'https://www.hud.gov/hudexchange',
    'file-home': 'https://files.hudexchange.info/',
    'competition': 'https://www.hud.gov/hud-partners/coc-program-competition',
    'dictionary': 'https://hud.maps.arcgis.com/sharing/rest/content/items/05d8ab23434e48e6a6fb766e892c3c43/data',
    'search': 'https://www.arcgis.com/sharing/rest/search?f=pjson&q=orgid%3AVTyQ9soqVukalItT%20AND%20%28title%3A%22Continuum%20of%20Care%22%20OR%20title%3ACoC%29&num=100',
    'arc-item-page': 'https://www.arcgis.com/home/item.html?id=c930d736b1764c259371fc7111e02740&sublayer=0',
    'old-hub': 'https://hub.arcgis.com/datasets/HUD::continuum-of-care-coc-grantee-areas?selectedAttribute=Shape__Area',
    'esri-web': 'https://www.esri.com/en-us/legal/terms/web-site-service',
    'esri-terms': 'https://www.esri.com/en-us/legal/terms/full-master-agreement',
    'exchange-policy': 'https://www.hudexchange.info/website-privacy-policies/',
    'item-metadata': 'https://www.arcgis.com/sharing/rest/content/items/c930d736b1764c259371fc7111e02740/info/metadata/metadata.xml?format=default',
    'item': 'https://www.arcgis.com/sharing/rest/content/items/c930d736b1764c259371fc7111e02740?f=pjson',
    'layer': 'https://services.arcgis.com/VTyQ9soqVukalItT/arcgis/rest/services/Continuum_of_Care_Grantee_Areas/FeatureServer/0?f=pjson',
    'hub': 'https://hudgis-hud.opendata.arcgis.com/datasets/HUD::continuum-of-care-coc-grantee-areas',
    'exchange-year': 'https://www.hudexchange.info/programs/coc/gis-tools/gis-tools-by-year/',
    'exchange-program': 'https://www.hudexchange.info/programs/coc/',
    'exchange-home': 'https://www.hudexchange.info/',
    'community': 'https://www.hud.gov/hud-partners/community-coc',
    'exchange': 'https://www.hudexchange.info/programs/coc/gis-tools/',
    'old-catalog': 'https://www.hud.gov/sites/dfiles/Main/documents/HUDPUBLICDATASET.JSON',
    'catalog': 'https://data.hud.gov/data.json',
}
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
        if length and not arguments.head:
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
        if arguments.save and (reply.status == 200 or address.endswith('/robots.txt')):
            destination = EVIDENCE / arguments.save
            with destination.open('xb') as output:
                output.write(body)
            with Path(str(destination) + '.json').open('x') as output:
                output.write(json.dumps(metadata, indent=2) + '\n')
        if reply.status != 200:
            raise SystemExit(f'HTTP {reply.status}. No further request.')
        if not arguments.head:
            if address in CATALOGS:
                show_catalog(body)
            elif reply.headers.get_content_type() == 'text/html':
                VisiblePage(address).feed(body.decode('utf-8', errors='replace'))
            elif reply.headers.get_content_type() in {'text/plain', 'application/json'}:
                print(body.decode('utf-8-sig'))


if __name__ == '__main__':
    main()
