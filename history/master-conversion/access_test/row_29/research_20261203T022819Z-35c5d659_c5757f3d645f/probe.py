"""Check CMS Provider of Services quarterly inventories and bounded official replies."""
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
CMS_HOST = 'data.cms.gov'
CMS_NEWS_HOST = 'www.cms.gov'
MAPBOX_REDACTION = b'[REDACTED MAPBOX CREDENTIAL]'
MAPBOX_HEADERS = (b'sk.', b'pk.')
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
TIMEOUT = 18
MAX_REQUESTS = 24
DELAY_SECONDS = 10.2
WORKS_LICENSE = 'https://www.usa.gov/government-works'
CREDENTIAL_PATTERN = re.compile(rb'(?<![a-zA-Z0-9_])(?:(?:sk|pk)\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}|sk\.(?:eyJ)[a-zA-Z0-9_.-]{20,}|(?:AKIA|ASIA)[A-Z0-9]{16}|gh[pousr]_[a-zA-Z0-9]{25,}|github_pat_[a-zA-Z0-9_]{25,}|AIza[a-zA-Z0-9_-]{35})')
HEADER_NAMES = ('Content-Type', 'Content-Length', 'Content-Encoding', 'Location', 'Retry-After')


class NoRedirect(HTTPRedirectHandler):
    """Record redirects without silently requesting another address."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def screen(body, label):
    """Fail closed before output on credentials; do not print a match."""
    matches = list(CREDENTIAL_PATTERN.finditer(body))
    if matches:
        # The authorized quarantine automatically protects the original before any export.
        quarantine_parent = Path.home() / '.substancenet-row29-credentials'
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
            if 'text/html' in metadata['headers'].get('Content-Type', ''):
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


FAMILIES = {
    'qies': 'Provider of Services File - Quality Improvement and Evaluation System',
    'iqies': 'Provider of Services File - Internet Quality Improvement and Evaluation System',
    'clia': 'Provider of Services File - Clinical Laboratories',
}
TERMS_FILES = ('legacy-catalog', 'api-faq', 'data-robots', 'data-robots-final',
               'works-policy', 'works-current', 'works-robots')
REUSE = ('Works of the U.S. Government are in the public domain, and you don’t need permission '
         'to reuse them, but an attribution to the agency as the source is appreciated.').encode()
NON_ENDORSEMENT = b'You cannot use government materials in a way that implies endorsement by a government agency, official, or employee.'
CHECK_TARGET = "2025-01-01"
TARGET = '2025-10-01'
CHECK_TARGET = "2025-01-01"
PRIOR_TARGET = '2016-10-01'
ACTIONS = ('sample', 'resources', 'prior-resources', 'method', 'dictionary', 'landing', 'headers', 'latest-resources', 'pdf', 'target-dictionary', 'q1-check', 'q1-resources', 'first-resources')


def verified_terms():
    """Verify provenance and confirm the CMS title-level licenses and common policy text."""
    evidence = {}
    for label in TERMS_FILES:
        meta = json.loads((PRIOR / 'requests' / f'{label}.json').read_bytes())
        body = (PRIOR / 'evidence' / f'{label}.txt').read_bytes()
        assert sha256(body).hexdigest() == meta['sha256'] and len(body) == meta['bytes'], label
        evidence[label] = (meta, body)
    assert REUSE in evidence['api-faq'][1]
    assert NON_ENDORSEMENT in evidence['works-current'][1]
    assert evidence['works-policy'][0]['address'] == WORKS_LICENSE
    assert evidence['works-current'][0]['address'].encode() in evidence['works-policy'][1]
    first_robots = evidence['data-robots'][0]
    assert first_robots['status'] == 302
    assert first_robots['redirect_not_followed'] == evidence['data-robots-final'][0]['address']
    return json.loads(evidence['legacy-catalog'][1])


def get_inventory(catalog):
    """Pair date-specific CSV and API entries without counting latest aliases as releases."""
    inventory = {}
    for family, title in FAMILIES.items():
        matches = [entry for entry in catalog['dataset'] if entry['title'] == title]
        assert len(matches) == 1
        entry = matches[0]
        assert entry['license'] == WORKS_LICENSE and entry['accessLevel'] == 'public'
        assert entry['accessRights'] == 'Open' and entry['accrualPeriodicity'] == 'R/P3M'
        assert entry['publisher']['name'] == 'Centers for Medicare & Medicaid Services'
        releases = {}
        latest = []
        for item in entry['distribution']:
            if item.get('description') == 'latest':
                latest.append(item)
                continue
            start = item['temporal'].split('/')[0]
            variants = releases.setdefault(start, {})
            assert item['format'] not in variants
            variants[item['format']] = item
        for variants in releases.values():
            assert set(variants) == {'CSV', 'API'}
            assert variants['CSV']['resourcesAPI'] == variants['API']['resourcesAPI']
            assert variants['CSV']['temporal'] == variants['API']['temporal']
        assert len(latest) == 1
        inventory[family] = {'title': title, 'page': entry['landingPage'], 'dictionary': entry['describedBy'],
                             'method': entry['references'][0], 'releases': releases, 'latest': latest[0]}
    return inventory


def main():
    """Run one bounded request for each named family/action, or produce the offline inventory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('requests', nargs='*')
    arguments = parser.parse_args()
    inventory = get_inventory(verified_terms())
    if not arguments.requests:
        (DIRECTORY / 'catalog-inventory.json').write_text(json.dumps(inventory, indent=2) + '\n')
    for request in arguments.requests:
        family, action = request.split(':')
        assert action in ACTIONS
        family_info = inventory[family]
        releases = family_info['releases']
        selected = releases[TARGET]
        method = 'GET'
        if action == 'sample':
            resource = selected['API']['accessURL'] + '?' + urlencode({'size': 1})
        elif action == 'resources':
            resource = selected['CSV']['resourcesAPI']
        elif action == 'prior-resources':
            resource = releases[PRIOR_TARGET]['CSV']['resourcesAPI']
        elif action == 'latest-resources':
            resource = releases[max(releases)]['CSV']['resourcesAPI']
        elif action in ("pdf", "target-dictionary"):
            metadata = json.loads((EVIDENCE / f"{family}-resources.json").read_bytes())
            assert metadata["status"] == 200
            body = (EVIDENCE / metadata["saved_body"]).read_bytes()
            assert sha256(body).hexdigest() == metadata["sha256"]
            descriptor = "Methodology" if action == "pdf" else "Dictionary"
            choices = [item for item in json.loads(body)["data"] if descriptor in item["name"]]
            assert len(choices) == 1
            resource = choices[0]["downloadURL"]
        elif action == "q1-resources":
            resource = releases[CHECK_TARGET]["CSV"]["resourcesAPI"]
        elif action == "first-resources":
            resource = releases[min(releases)]["CSV"]["resourcesAPI"]
        elif action == "q1-check":
            resource = releases[CHECK_TARGET]["API"]["accessURL"] + "?" + urlencode({"size": 1})
        elif action == 'headers':
            resource = selected['CSV']['downloadURL']
            method = 'HEAD'
        elif action == 'landing':
            resource = family_info['page']
        else:
            resource = family_info[action]
        fetch(f'{family}-{action}', resource, method)


if __name__ == '__main__':
    main()
