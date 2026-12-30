"""Collect bounded documentation and metadata for the row 11 successor search."""
import datetime
import hashlib
import json
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request

HOSTS = {'data.cdc.gov', 'www.cdc.gov'}
PORTAL = 'https://data.cdc.gov'
CDC = 'https://www.cdc.gov'
OUTPUT = pathlib.Path(__file__).resolve().parent / 'evidence'
MAX_BYTES = 512_000
TIMEOUT_SECONDS = 12
PAUSE_SECONDS = 1.2
TOKEN_MARKER = re.compile(rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|\b(?:gh[pousr]_[A-Za-z0-9]+|github_pat_[A-Za-z0-9_]+|AKIA[A-Z0-9]{16})\b')
CATALOG_QUERIES = {
    'small-area': 'small area estimation drug overdose',
    'county-mortality': 'county level drug overdose mortality',
    'smoothed-rates': 'smoothed overdose death rates',
    'recent-models': 'drug overdose mortality modeled county 2024',
    'empirical-bayes': 'empirical bayes drug poisoning',
    'mapping-portal': 'mapping injury overdose violence county',
    'provisional-county': 'provisional county drug overdose deaths',
}
DOC_PATHS = {
    'nchs-overdose-topic': '/nchs/fastats/drug-overdoses.htm',
    'nchs-visualizations-index': '/nchs/data-visualization/index.htm',
    'cdc-overdose-data-resources': '/overdose-prevention/data-research/index.html',
    'nchs-provisional-overdose': '/nchs/nvss/vsrr/drug-overdose-data.htm',
    'nchs-db522': '/nchs/products/databriefs/db522.htm',
}
NOTES = pathlib.Path(__file__).resolve().parent / 'request_log.jsonl'


class OfficialHostsOnly(urllib.request.HTTPRedirectHandler):
    """Stop a redirect leaving the worker's assigned hosts."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        """Reject any redirect outside the assigned HTTPS origins."""
        parsed = urllib.parse.urlsplit(new_url)
        if parsed.scheme != 'https' or parsed.netloc not in HOSTS:
            raise urllib.error.HTTPError(request.full_url, code, 'redirect outside assigned hosts', headers, file_pointer)
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


def fetch(label, url):
    """Log one bounded request and save its body only after a credential check."""
    OUTPUT.mkdir(exist_ok=True)
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    record = {'name': label, 'address': url, 'retrieved_at_utc': started}
    opener = urllib.request.build_opener(OfficialHostsOnly())
    try:
        try:
            response = opener.open(urllib.request.Request(url, headers={'User-Agent': 'SubstanceNet research metadata review'}), timeout=TIMEOUT_SECONDS)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            payload = response.read(MAX_BYTES + 1)
            record.update(status=response.code, final_address=response.geturl(), content_type=response.headers.get('Content-Type'), bytes_read=len(payload))
        if len(payload) > MAX_BYTES:
            record['evidence'] = 'body over cap; not retained'
        elif TOKEN_MARKER.search(payload):
            record['evidence'] = 'credential-pattern match; body not retained'
        else:
            output_file = OUTPUT / (label + '.body')
            with output_file.open('xb') as output:
                output.write(payload)
            record.update(evidence=f'evidence/{output_file.name}', sha256=hashlib.sha256(payload).hexdigest())
    except (urllib.error.URLError, OSError) as error:
        record['error_type'] = type(error).__name__
        record['error'] = str(error)
    with NOTES.open('a') as notes:
        notes.write(json.dumps(record) + '\n')
    print(label, record.get('status'), record.get('bytes_read'), record.get('error', ''), flush=True)
    time.sleep(PAUSE_SECONDS)


def run():
    """Search alternate titles, check live year coverage, then read official discovery pages."""
    year_query = urllib.parse.urlencode({'$select': 'year,count(*) as source_rows', '$where': 'year >= 2021', '$group': 'year', '$order': 'year', '$limit': 10})
    fetch('incumbent-recent-years', f'{PORTAL}/resource/rpvx-m2md.json?{year_query}')
    for label, phrase in CATALOG_QUERIES.items():
        query = urllib.parse.urlencode({'search_context': 'data.cdc.gov', 'q': phrase, 'limit': 18, 'only': 'datasets'})
        fetch(label, f'{PORTAL}/api/catalog/v1?{query}')
    for label, path in DOC_PATHS.items():
        fetch(label, CDC + path)


if __name__ == '__main__':
    run()
