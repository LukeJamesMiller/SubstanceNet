"""Retrieve HUD Fair Market Rent archival evidence using reviewed, public Wayback routes."""
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parent
REPOSITORY = Path('/home/substancenet/SubstanceNet')
ARCHIVE_EVIDENCE = REPOSITORY / 'collection_records/hrsa-sites/archive-recovery'
HUD_EVIDENCE = REPOSITORY / 'access_test'
ARCHIVE_ORG_EVIDENCE = REPOSITORY / 'collection_records/hrsa-shortage-areas/archive-recovery/evidence'
RECEIPTS = ROOT / 'receipts'
BODIES = ROOT / 'private-bodies'
HOLDBACK = ROOT / 'credential-quarantine'
HOST = 'web.archive.org'
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 32 * 1024 * 1024
TIMEOUT = 13
PATTERNS = (
    rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{8,}',
    rb'\b(?:ghp_|github_pat_|AIza|AKIA)[A-Za-z0-9_-]{16,}',
    rb'(?:X-Amz-Signature|X-Goog-Signature)=[0-9a-fA-F]{16,}',
)


class NoRedirect(HTTPRedirectHandler):
    """Leave redirect validation to the next explicitly named request."""
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def digest(body):
    """Return a SHA-256 digest for the unmodified bytes."""
    return hashlib.sha256(body).hexdigest()


def policy():
    """Check previously reviewed archive and HUD terms and robots evidence before requests."""
    pairs = [
        (ARCHIVE_EVIDENCE / 'robots-wayback-response.txt', ARCHIVE_EVIDENCE / 'robots-wayback.json'),
        (ARCHIVE_EVIDENCE / 'ia-terms-metadata-response.json', ARCHIVE_EVIDENCE / 'ia-terms-metadata.json'),
    ]
    for path in ('row_05/evidence/hud-pub.pdf', 'row_05/evidence/hud-govern.pdf',
                 'row_04/evidence/q002-hud-robots.txt'):
        pairs.append((HUD_EVIDENCE / path, HUD_EVIDENCE / (path + '.json')))
    evidence = []
    for body_path, receipt_path in pairs:
        receipt = json.loads(receipt_path.read_bytes())
        if digest(body_path.read_bytes()) != receipt['sha256']:
            raise ValueError(f'Policy hash mismatch: {body_path.name}')
        evidence.append({'body': str(body_path.relative_to(REPOSITORY)),
                         'receipt': str(receipt_path.relative_to(REPOSITORY)),
                         'sha256': receipt['sha256']})
    robots = json.loads(pairs[0][1].read_bytes())
    if robots['http_status'] != 404 or robots['url'] != f'https://{HOST}/robots.txt':
        raise ValueError('Expected the recorded 404 robots response under Q-002')
    archive_robots_path = ARCHIVE_ORG_EVIDENCE / 'archive-org-robots.body'
    archive_robots_receipt = ARCHIVE_ORG_EVIDENCE / 'archive-org-robots.json'
    archive_robots = json.loads(archive_robots_receipt.read_bytes())
    if archive_robots['status'] != 200 or archive_robots['requested_url'] != 'https://archive.org/robots.txt':
        raise ValueError('Unexpected archive.org robots receipt')
    if digest(archive_robots_path.read_bytes()) != archive_robots['sha256']:
        raise ValueError('Archive.org robots hash mismatch')
    if re.findall(r'(?im)^disallow:\s*(\S+)', archive_robots_path.read_text()) != ['/control/', '/report/']:
        raise ValueError('Unexpected archive.org robots directives')
    evidence.append({'body': str(archive_robots_path.relative_to(REPOSITORY)),
                     'receipt': str(archive_robots_receipt.relative_to(REPOSITORY)),
                     'sha256': archive_robots['sha256']})
    return evidence


def capture_address(address):
    """Restrict requests to Wayback CDX or public HUD FMR replay paths."""
    parts = urlsplit(address)
    if parts.scheme == 'https' and parts.netloc == 'archive.org' and not parts.fragment:
        return parts.path == '/wayback/available'
    if parts.scheme != 'https' or parts.netloc != HOST or parts.fragment:
        return False
    if parts.path == '/cdx/search/cdx':
        return True
    return bool(re.match(r'/web/(?:\d{4,14}(?:id_)?|\*)/https?://(?:www\.)?huduser\.gov/portal/datasets/fmr',
                         parts.path, re.IGNORECASE))


def fetch(name, address):
    """Make one unauthenticated GET and save safe response metadata and original body."""
    if not re.fullmatch(r'[a-z0-9-]+', name) or not capture_address(address):
        raise ValueError('Invalid name or out-of-scope Wayback address')
    for directory in (RECEIPTS, BODIES, HOLDBACK):
        directory.mkdir(mode=0o700, exist_ok=True)
    receipt_path = RECEIPTS / f'{name}.json'
    if receipt_path.exists():
        raise FileExistsError('Unchanged request already sent')
    for prior in RECEIPTS.glob('*.json'):
        if json.loads(prior.read_bytes())['url'] == address:
            raise FileExistsError('Unchanged request already sent under another name')
    receipt = {'url': address, 'method': 'GET', 'policies': policy(), 'archive_access_ruling': 'Q-044',
               'robots_decision': ('Q-002: saved Wayback 404 sets no rule' if urlsplit(address).netloc == HOST
                                   else 'Q-002: saved archive.org robots permits /wayback/available'),
               'requested_utc': datetime.now(UTC).isoformat()}
    body = b''
    try:
        request = Request(address, headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.code
            headers = ('Content-Length', 'Content-Type', 'Content-Encoding', 'Memento-Datetime',
                       'X-Archive-Orig-Content-Length', 'X-Archive-Orig-Content-Type',
                       'Retry-After', 'X-Mitmproxy-Blocked-Reason')
            receipt['headers'] = {header: response.headers[header] for header in headers if header in response.headers}
            if response.headers.get('Location'):
                location = urljoin(address, response.headers['Location'])
                if capture_address(location) and not urlsplit(location).query:
                    receipt['reviewable_redirect'] = location
                else:
                    receipt['redirect_not_followed'] = True
            body = response.read(MAX_BYTES + 1)
        advertised = receipt['headers'].get('Content-Length')
        receipt['complete'] = len(body) <= MAX_BYTES and (advertised is None or int(advertised) == len(body))
    except (OSError, URLError, ValueError) as error:
        receipt['error_type'] = type(getattr(error, 'reason', error)).__name__
        receipt['complete'] = False
    hits = sum(len(re.findall(pattern, body)) for pattern in PATTERNS)
    body_path = (HOLDBACK if hits else BODIES) / f'{name}.body'
    with body_path.open('xb') as stream:
        stream.write(body)
    receipt.update(body=str(body_path.relative_to(ROOT)), bytes=len(body), sha256=digest(body),
                   credential_pattern_hits=hits, finished_utc=datetime.now(UTC).isoformat())
    with receipt_path.open('x') as stream:
        json.dump(receipt, stream, indent=2)
        stream.write('\n')
    print(name, receipt.get('status'), len(body), receipt.get('reviewable_redirect'), receipt.get('error_type'))


if __name__ == '__main__':
    fetch(*sys.argv[1:])
