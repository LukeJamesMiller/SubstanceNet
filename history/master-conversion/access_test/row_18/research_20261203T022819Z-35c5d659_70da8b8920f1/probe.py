"""Check CMS provider-level Part D publications without saving bulk files."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import socket
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

DIRECTORY = Path(__file__).resolve().parent
PRIOR = DIRECTORY.parents[1] / 'row_16'
EVIDENCE = DIRECTORY / 'evidence'
TITLE = 'Medicare Part D Prescribers - by Provider'
CMS_HOST = 'data.cms.gov'
CMS_NEWS_HOST = 'www.cms.gov'
NEWSROOM = f'https://{CMS_NEWS_HOST}/newsroom/fact-sheets/'
HISTORY_SLUGS = ('cms-releases-prescriber-level-medicare-data-first-time', 'updated-prescriber-level-medicare-data')
MAPBOX_REDACTION = b'[REDACTED MAPBOX CREDENTIAL]'
MAPBOX_HEADERS = (b'sk.', b'pk.')
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
TIMEOUT = 18
MAX_REQUESTS = 24
DELAY_SECONDS = 10.2
TARGET_YEARS = (2014, *range(2016, 2025))
WORKS_LICENSE = 'https://www.usa.gov/government-works'
SAMPLE_COLUMNS = ('Prscrbr_NPI', 'Prscrbr_State_Abrvtn', 'Prscrbr_Zip5', 'Tot_Clms', 'Opioid_Tot_Clms', 'Opioid_Prscrbr_Rate')
CREDENTIAL_PATTERN = re.compile(rb'(?<![a-zA-Z0-9_])(?:(?:sk|pk)\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}|sk\.(?:eyJ)[a-zA-Z0-9_.-]{20,}|(?:AKIA|ASIA)[A-Z0-9]{16}|gh[pousr]_[a-zA-Z0-9]{25,}|github_pat_[a-zA-Z0-9_]{25,}|AIza[a-zA-Z0-9_-]{35})')
HEADER_NAMES = ('Content-Type', 'Content-Length', 'Content-Encoding', 'Location', 'Retry-After')


class NoRedirect(HTTPRedirectHandler):
    """Record redirects without silently requesting another address."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def catalog_entry():
    """Verify the reused catalog and select the exact provider product."""
    metadata = json.loads((PRIOR / 'requests/legacy-catalog.json').read_bytes())
    body = (PRIOR / 'evidence/legacy-catalog.txt').read_bytes()
    assert sha256(body).hexdigest() == metadata['sha256']
    catalog = json.loads(body)
    matches = [entry for entry in catalog['dataset'] if entry['title'] == TITLE]
    assert len(matches) == 1
    entry = matches[0]
    assert entry['license'] == WORKS_LICENSE and entry['accessLevel'] == 'public'
    return entry


def annual_distributions(entry):
    """Pair CMS's dated CSV and API by the shared resources address."""
    paired = {}
    for file_entry in entry['distribution']:
        data_year = int(file_entry['temporal'][:4])
        year_entries = paired.setdefault(data_year, {})
        distribution_kind = file_entry['format']
        if distribution_kind == 'API' and file_entry['accessURL'] + '-viewer' == entry['identifier']:
            continue
        assert distribution_kind not in year_entries
        year_entries[distribution_kind] = file_entry
    for year_entries in paired.values():
        assert set(year_entries) == {'CSV', 'API'}
        assert year_entries['CSV']['resourcesAPI'] == year_entries['API']['resourcesAPI']
    return paired


def screen(body, label):
    """Fail closed before output on credentials; do not print a match."""
    matches = list(CREDENTIAL_PATTERN.finditer(body))
    if matches:
        # The authorized quarantine automatically protects the original before any export.
        quarantine_parent = Path.home() / '.substancenet-row18-credentials'
        quarantine_parent.mkdir(mode=0o700, exist_ok=True)
        assert quarantine_parent.stat().st_mode & 0o077 == 0
        original_hash = sha256(body).hexdigest()
        private_file = quarantine_parent / original_hash
        if not private_file.exists():
            private_file.touch(mode=0o600, exist_ok=False)
            private_file.write_bytes(body)
        assert private_file.stat().st_mode & 0o077 == 0
        assert private_file.read_bytes() == body
        raise AssertionError(f'{label}: credential candidates quarantined, {len(matches)} match(es); no public body saved')


def html_for_publication(body, label):
    """Quarantine original HTML and replace only incidental Mapbox credential spans."""
    matches = list(CREDENTIAL_PATTERN.finditer(body))
    if not matches:
        return body, 0
    if not all(match.group().startswith(MAPBOX_HEADERS) for match in matches):
        screen(body, label)
    try:
        screen(body, label)
    except AssertionError as quarantine_notice:
        if 'credential candidates quarantined' not in str(quarantine_notice):
            raise
    sanitized = CREDENTIAL_PATTERN.sub(MAPBOX_REDACTION, body)
    screen(sanitized, label)
    return sanitized, len(matches)


def fetch(label, url, method='GET'):
    """Save a bounded official CMS reply with provenance after screening."""
    host = urlparse(url).netloc
    assert urlparse(url).scheme == 'https' and host in (CMS_HOST, CMS_NEWS_HOST)
    robots_file = 'data-robots-final.txt' if host == CMS_HOST else 'cms-robots.txt'
    robots = RobotFileParser()
    robots.parse((PRIOR / 'evidence' / robots_file).read_text().splitlines())
    assert robots.can_fetch(USER_AGENT, url)
    if host == CMS_HOST:
        assert robots.crawl_delay(USER_AGENT) == 10
    EVIDENCE.mkdir(exist_ok=True)
    assert not (EVIDENCE / f'{label}.json').exists()
    previous = sorted(EVIDENCE.glob('*.json'), key=lambda item: item.stat().st_mtime)
    assert len(previous) < MAX_REQUESTS
    if previous:
        seconds_since = time.time() - previous[-1].stat().st_mtime
        time.sleep(max(0, DELAY_SECONDS - seconds_since))
    request_time = datetime.now(timezone.utc).isoformat()
    opener = build_opener(NoRedirect())
    request = Request(url, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'}, method=method)
    metadata = {'url': url, 'method': method, 'retrieved_utc': request_time}
    try:
        try:
            reply = opener.open(request, timeout=TIMEOUT)
        except HTTPError as response_error:
            reply = response_error
        with reply:
            metadata['status'] = reply.status
            metadata['headers'] = {name: reply.headers[name] for name in HEADER_NAMES if name in reply.headers}
            length = metadata['headers'].get('Content-Length')
            if method != 'HEAD' and length and int(length) > MAX_BYTES:
                raise ValueError('Advertised response body exceeds 10 MB')
            body = reply.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError('Response body exceeds 10 MB')
    except (URLError, TimeoutError, socket.timeout, ValueError) as request_error:
        metadata['error'] = type(request_error).__name__
        metadata['detail'] = str(request_error)
        metadata['saved_body'] = None
    else:
        metadata['bytes'] = len(body)
        metadata['sha256'] = sha256(body).hexdigest()
        metadata['saved_body'] = f'{label}.body' if method != 'HEAD' else None
        if metadata['saved_body']:
            if label.startswith('history-') and 'text/html' in metadata['headers'].get('Content-Type', ''):
                body, redaction_count = html_for_publication(body, label)
                if redaction_count:
                    metadata['saved_body'] = f'{label}.sanitized.body'
                    metadata['sanitization'] = {
                        'method': 'Replace each incidental Mapbox credential span only.',
                        'count': redaction_count, 'bytes': len(body), 'sha256': sha256(body).hexdigest(),
                    }
            screen(body, label)
    serialized = (json.dumps(metadata, indent=2) + '\n').encode()
    screen(serialized, f'{label} metadata')
    if metadata['saved_body']:
        (EVIDENCE / metadata['saved_body']).write_bytes(body)
    (EVIDENCE / f'{label}.json').write_bytes(serialized)
    print(label, metadata.get('status'), metadata.get('bytes'), metadata.get('error'), flush=True)


def read_evidence(label):
    """Read and verify a previously recorded original response."""
    metadata = json.loads((EVIDENCE / f'{label}.json').read_bytes())
    assert metadata['status'] == 200
    body = (EVIDENCE / metadata['saved_body']).read_bytes()
    assert sha256(body).hexdigest() == metadata['sha256'] and len(body) == metadata['bytes']
    return body


def main():
    """Separate metadata discovery and the one permitted numerical request."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', choices=('discovery', 'resources', 'methodology', 'sample', 'headers', 'dictionary-pdf', 'history'))
    parser.add_argument('years', type=int, nargs='*')
    arguments = parser.parse_args()
    entry = catalog_entry()
    years = annual_distributions(entry)
    latest = years[max(years)]['API']
    if arguments.task == 'discovery':
        fetch('product', entry['landingPage'])
        fetch('resources-2024', latest['resourcesAPI'])
        fetch('api-dictionary', latest['describedBy'])
    elif arguments.task == 'resources':
        for year in arguments.years:
            assert year in TARGET_YEARS
            fetch(f'resources-{year}', years[year]['API']['resourcesAPI'])
    elif arguments.task == 'methodology':
        resources = json.loads(read_evidence('resources-2024'))['data']
        methodology = [resource for resource in resources if 'methodology' in resource['name'].lower()]
        assert len(methodology) == 1
        fetch('methodology', methodology[0]['downloadURL'])
    elif arguments.task == 'sample':
        dictionary = json.loads(read_evidence('api-dictionary'))
        for column in SAMPLE_COLUMNS:
            assert column in json.dumps(dictionary)
        params = urlencode({'size': 1, 'column': ','.join(SAMPLE_COLUMNS)})
        fetch('one-provider', f"{latest['accessURL']}?{params}")
    elif arguments.task == 'dictionary-pdf':
        resources = json.loads(read_evidence('resources-2024'))['data']
        dictionaries = [resource for resource in resources if 'data dictionary' in resource['name'].lower()]
        assert len(dictionaries) == 1
        fetch('dictionary-pdf', dictionaries[0]['downloadURL'])
    elif arguments.task == 'history':
        for slug in HISTORY_SLUGS:
            fetch(f'history-{slug}', NEWSROOM + slug)
    elif arguments.task == 'headers':
        fetch('csv-2024-headers', years[max(years)]['CSV']['downloadURL'], 'HEAD')


if __name__ == '__main__':
    main()
