"""Retrieve only the two Q-043 priority replays; archive timestamps are not reporting dates."""
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPO = Path(__file__).resolve().parents[4]
RECORD = REPO / 'collection_records/hrsa-shortage-areas/archive-recovery'
INDEX = RECORD / 'replay-candidates.json'
OUTPUT = Path('march-2024')
TARGETS = {'20240303095511': 'primary-care', '20240303095514': 'mental-health'}
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
HEADER_NAMES = {'content-type', 'content-length', 'content-encoding', 'location', 'date', 'retry-after', 'memento-datetime', 'x-archive-orig-content-type', 'x-archive-orig-content-length', 'x-archive-src', 'x-mitmproxy-blocked-reason'}
MAXIMUM_BYTES = 10_000_000


class ExactReplayOnly(HTTPRedirectHandler):
    """Do not follow redirects, which can substitute a different date or source."""

    def redirect_request(self, request, response, code, message, headers, newurl):
        """Leave the redirect response available for the receipt."""
        return None


def fetch(entry, discipline):
    """Preserve the replay response and validate the raw publisher payload by CDX digest."""
    path = OUTPUT / discipline
    path.mkdir()
    request = Request(entry['replay_url'], headers={'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity'})
    receipt = {
        'index_entry': entry, 'discipline': discipline, 'method': 'GET',
        'requested_utc': datetime.now(timezone.utc).isoformat(), 'user_agent': USER_AGENT,
        'archive_access_authority': 'Q-043', 'publisher_license_authority': 'Q-016',
        'verified_observation_as_of': None,
    }
    try:
        try:
            response = build_opener(ExactReplayOnly()).open(request, timeout=30)
        except HTTPError as error:
            response = error
        with response:
            receipt['http_status'] = response.code
            receipt['final_url'] = response.geturl()
            receipt['headers'] = {name.lower(): value for name, value in response.headers.items() if name.lower() in HEADER_NAMES}
            body = response.read(MAXIMUM_BYTES + 1)
        receipt['retrieved_utc'] = datetime.now(timezone.utc).isoformat()
        if len(body) > MAXIMUM_BYTES:
            raise ValueError('Response exceeded the 10 MB retrieval cap')
        receipt['file_bytes'] = len(body)
        receipt['sha256'] = hashlib.sha256(body).hexdigest()
        receipt['payload_cdx_digest'] = base64.b32encode(hashlib.sha1(body).digest()).decode('ascii')
        receipt['cdx_digest_matches'] = receipt['payload_cdx_digest'] == entry['digest']
        receipt['pdf_signature_and_eof'] = body.startswith(b'%PDF-') and body.rstrip().endswith(b'%%EOF')
        receipt['detected_mapbox_secret_pattern_count'] = len(re.findall(rb'\bsk\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+', body))
        verified = (receipt['http_status'] == 200 and receipt['final_url'] == entry['replay_url']
                    and receipt["cdx_digest_matches"] and receipt["pdf_signature_and_eof"]
                    and receipt["headers"].get("x-archive-orig-content-length") == str(len(body)))
        receipt['verified_publisher_pdf'] = verified
        filename = entry['original'].rsplit('/', 1)[-1] if verified else 'private-response.body'
        if receipt['detected_mapbox_secret_pattern_count']:
            filename = 'private-response.body'
        (path / filename).write_bytes(body)
        receipt['local_response_file'] = filename
    except (URLError, OSError, ValueError) as error:
        receipt['error'] = str(error)
    (path / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(discipline, receipt.get('http_status'), receipt.get('file_bytes'), receipt.get('verified_publisher_pdf'), receipt.get('error', ''), flush=True)
    return receipt


def main():
    """Read approved evidence at its recorded paths and run at most one request per target."""
    robots = json.loads((RECORD / 'evidence/wayback-robots.json').read_text())
    if robots['status'] != 404:
        raise ValueError('Expected the robots response already recorded for web.archive.org')
    entries = {entry['timestamp']: entry for entry in json.loads(INDEX.read_text()) if entry['timestamp'] in TARGETS}
    if entries.keys() != TARGETS.keys():
        raise ValueError('Expected two exact PDF captures')
    OUTPUT.mkdir()
    for timestamp, discipline in TARGETS.items():
        entry = entries[timestamp]
        if entry['mimetype'] != 'application/pdf' or not entry['replay_url'].startswith(f'https://web.archive.org/web/{timestamp}id_/https://data.hrsa.gov/'):
            raise ValueError('Unexpected capture metadata')
        receipt = fetch(entry, discipline)
        if receipt.get('http_status') in (429, 503) or receipt.get('headers', {}).get('retry-after'):
            break
        time.sleep(3)


if __name__ == '__main__':
    main()
