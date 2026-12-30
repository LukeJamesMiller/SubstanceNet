"""Check public Drive handoff file pages without saving preview HTML or session material."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from urllib import error, parse, request, robotparser
import json
import re
import time

ARTIFACTS = Path(__file__).resolve().parent
ROOT = ARTIFACTS.parents[2]
DRIVE_RECORDS = ROOT / 'collection_records/drive'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
PAUSE_SECONDS = 1.1
TIMEOUT_SECONDS = 25
COUNTY = 'la.data.64.County.txt'
TARGETS = (COUNTY, 'la.series.txt')
PUBLISHER_DIRECTORY = 'https://download.bls.gov/pub/time.series/la/'
PUBLIC_HOST = 'drive.google.com'


class NoRedirect(request.HTTPRedirectHandler):
    """Never follow a redirect before its destination rules have been checked."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = request.build_opener(NoRedirect)


def fetch(address, method='GET'):
    """Bound reading and record only non-sensitive response metadata."""
    when = datetime.now(timezone.utc).isoformat()
    metadata = dict(method=method, url=address, checked_utc=when)
    try:
        response = OPENER.open(request.Request(address, method=method, headers={'User-Agent': AGENT}),
                               timeout=TIMEOUT_SECONDS)
    except error.HTTPError as failure:
        response = failure
    except (error.URLError, TimeoutError) as failure:
        metadata['error_type'] = type(failure).__name__
        metadata['error'] = str(getattr(failure, 'reason', failure))
        return metadata, None
    with response:
        metadata['status'] = response.status
        metadata['type'] = response.headers.get('Content-Type')
        metadata['advertised_bytes'] = response.headers.get('Content-Length')
        if response.headers.get('Location'):
            destination = parse.urlsplit(response.headers['Location'])
            metadata['redirect_host'] = destination.hostname
        if method == 'HEAD':
            return metadata, None
        advertised_bytes = metadata['advertised_bytes']
        if advertised_bytes and advertised_bytes.isdecimal() and int(advertised_bytes) > MAX_BYTES:
            metadata['error'] = 'Advertised length exceeds access-test limit. Body not read.'
            return metadata, None
        try:
            body = response.read(MAX_BYTES + 1)
        except (error.URLError, TimeoutError) as failure:
            metadata['error_type'] = type(failure).__name__
            return metadata, None
    if len(body) > MAX_BYTES:
        metadata['error'] = 'Response exceeded access-test limit. Body discarded.'
        return metadata, None
    metadata['body_bytes_read'] = len(body)
    metadata['body_sha256'] = sha256(body).hexdigest()
    return metadata, body


def original_name(name):
    """Map the Drive display name to the guide's URL, not to a renamed original."""
    return 'la.txt' if name == 'la.txt' else name.removesuffix('.txt')


def viewer_evidence(body, file_id):
    """Only extract an ID-matched public download link and whitelisted size metadata."""
    html_text = body.decode('utf-8', errors='replace')
    html_text = html_text.replace(r'\u003d', '=').replace(r'\u0026', '&').replace('&amp;', '&')
    urls = re.findall(r'https://(?:drive\.google\.com/uc|drive\.usercontent\.google\.com/download)\?[^\s"<>\\]+', html_text)
    canonical = set()
    for address in urls:
        parts = parse.urlsplit(address)
        query = parse.parse_qs(parts.query)
        if query.get('id') == [file_id] and set(query) <= {'id', 'export'}:
            canonical.add(address)
    facts = dict(public_download_urls=sorted(canonical))
    declared = re.findall(r'"(?:sizeBytes|fileSize|file_size|contentLength)"\s*:\s*"?(\d+)"?', html_text)
    if declared:
        facts['named_size_metadata'] = sorted({int(value) for value in declared})
    return facts


def probe():
    """Examine the county and series entries only; no bulk body is requested."""
    robots_metadata = json.loads((DRIVE_RECORDS / 'robots.txt.json').read_text())
    rules_body = (DRIVE_RECORDS / 'robots.txt').read_bytes()
    assert sha256(rules_body).hexdigest() == robots_metadata['sha256']
    assert robots_metadata['status'] == 200
    rules = robotparser.RobotFileParser()
    rules.parse(rules_body.decode().splitlines())
    inventory = json.loads((DRIVE_RECORDS / 'visible-files.json').read_text())
    observations = []
    for entry in inventory:
        if entry['file_name'] not in TARGETS:
            continue
        address = entry['view_url']
        assert parse.urlsplit(address).netloc == PUBLIC_HOST
        assert rules.can_fetch(AGENT, address)
        facts, body = fetch(address)
        facts.update(entry)
        facts['publisher_url'] = PUBLISHER_DIRECTORY + original_name(entry['file_name'])
        facts['publisher_retrieval_utc'] = None
        facts['publisher_retrieval_note'] = 'Owner says publisher retrieval was moments before upload; verified upload timestamp unavailable.'
        if facts.get('status') == 200 and body is not None:
            facts.update(viewer_evidence(body, entry['drive_file_id']))
            facts['drive_preview_body_not_retained'] = True
        observations.append(facts)
        (ARTIFACTS / 'probe.json').write_text(json.dumps(observations, indent=2) + '\n')
        time.sleep(PAUSE_SECONDS)
    assert len(observations) == len(TARGETS)


if __name__ == '__main__':
    probe()
