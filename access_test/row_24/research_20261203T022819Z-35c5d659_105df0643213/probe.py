"""Save bounded CDC AtlasPlus access evidence, never following redirects implicitly."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / 'evidence'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
TIMEOUT = 18
DELAY = 1.1
TOKEN_PATTERN = re.compile(rb'\b(?:sk|pk|tk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{8,}|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}', re.I)


class PreserveRedirect(urllib.request.HTTPRedirectHandler):
    """Make the redirect a recorded response rather than a new request."""
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


OPENER = urllib.request.build_opener(PreserveRedirect)


def search(query, scope=None, rows=25):
    """Request CDC's published search results with page-context snippets."""
    parameters = {'wt': 'json', 'q': query, 'rows': rows, 'fl': 'title,url,description,date'}
    if scope:
        parameters['fq'] = scope
    return 'https://search.cdc.gov/srch/internet/browse2?' + urllib.parse.urlencode(parameters)


REQUESTS = {
    'search-atlas': ('GET', search('"AtlasPlus"')),
    'search-rules': ('GET', search('"AtlasPlus" AND ("suppression" OR "confidentiality" OR "citation" OR "download")')),
    'portal-atlas': ('GET', 'https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=AtlasPlus&limit=50'),
    'atlas-home': ('GET', 'https://www.cdc.gov/nchhstp/about/atlasplus.html'),
    'atlas-legacy': ('GET', 'https://www.cdc.gov/nchhstp/atlas/index.htm'),
    'gis-robots': ('GET', 'https://gis.cdc.gov/robots.txt'),
    'gis-atlas': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/main.html'),
    'gis-overview': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/eventHandlers/overviewEventHandler.js'),
    'gis-footnotes': ('GET', 'https://gis.cdc.gov/api/AtlasPlus/getFootnotes'),
    'gis-main-script': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/main.bundle.js'),
    'gis-application': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/0.bundle.js'),
    'gis-vendor-script': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/vendor.bundle.js'),
    'search-license': ('GET', search('"AtlasPlus" AND ("terms of use" OR "data use agreement" OR "data use policy" OR "redistribution" OR "copyright" OR "public domain")', rows=15)),
    'search-atlas-updates': ('GET', search('"AtlasPlus" AND ("HIV diagnoses" OR "hepatitis") AND ("updated" OR "new data" OR "release")', 'title:("Connections Newsletter" OR "AtlasPlus" OR "Surveillance Report")', rows=20)),
    'gis-maps': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/maps.html'),
    'gis-charts': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/charts.html'),
    'gis-glossary': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/Content/docs/AtlasPlusGlossary.pdf'),
    'gis-statistics': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/Scripts/widgets/statistics.js'),
    'gis-tables': ('GET', 'https://gis.cdc.gov/grasp/nchhstpatlas/tables.html'),
    'search-hcv': ('GET', search('"hepatitis C" AND "AtlasPlus" AND ("acute" OR "chronic")', rows=15)),
    'search-hcv-coverage': ('GET', search('"AtlasPlus" AND ("viral hepatitis data" OR "acute hepatitis C" OR "hepatitis surveillance data") AND ("2023" OR "2024" OR "2025" OR "2000")', rows=15)),
    'search-historic-file': ('GET', search('"Atlas Plus Historic Data Extract" OR "historic data extract" OR "AtlasPlusHistorical"', 'url:*cdc.gov* AND (url:*nchhstp* OR url:*atlas*)', rows=12)),
    'search-hiv': ('GET', search('"AtlasPlus" AND "diagnoses" AND ("county" OR "suppressed")', rows=15)),
    'search-historic': ('GET', search('"Historic Data Extract" OR "Atlas Plus Supporting Documentation"')),
}


def capture(label):
    """Record status, provenance and an unmodified body when safe and bounded."""
    method, address = REQUESTS[label]
    if (EVIDENCE / f'{label}.json').exists():
        raise ValueError(f'Already requested: {label}')
    request = urllib.request.Request(address, method=method, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    metadata = {'address': address, 'method': method, 'user_agent': USER_AGENT, 'utc': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    try:
        try:
            response = OPENER.open(request, timeout=TIMEOUT)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            metadata.update(status=response.status, content_type=response.headers.get('Content-Type'), content_length=response.headers.get('Content-Length'))
            location = response.headers.get('Location')
            if location and not urllib.parse.urlparse(location).query and not TOKEN_PATTERN.search(location.encode()):
                metadata['location'] = location
            if method != 'HEAD':
                body = response.read(MAX_BYTES + 1)
                metadata['bytes'] = len(body)
                if len(body) > MAX_BYTES:
                    metadata['error'] = 'Read limit exceeded; body not saved.'
                elif TOKEN_PATTERN.search(body):
                    metadata['error'] = 'Potential incidental credentials detected; body not saved.'
                else:
                    metadata['sha256'] = hashlib.sha256(body).hexdigest()
                    metadata['body'] = f'{label}.body'
                    (EVIDENCE / metadata['body']).write_bytes(body)
    except (OSError, ValueError) as error:
        metadata['error'] = f'{type(error).__name__}: {error}'
    (EVIDENCE / f'{label}.json').write_text(json.dumps(metadata, indent=2) + '\n')
    print(label, metadata.get('status'), metadata.get('bytes'), metadata.get('error', ''), flush=True)
    time.sleep(DELAY)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('labels', nargs='+', choices=REQUESTS)
    arguments = parser.parse_args()
    for label in arguments.labels:
        capture(label)
