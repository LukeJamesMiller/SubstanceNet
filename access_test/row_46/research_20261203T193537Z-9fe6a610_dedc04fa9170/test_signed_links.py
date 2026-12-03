"""Check two Q-019 FBI downloads without retaining live signed query values."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.parent / 'research_20261203T022819Z-35c5d659_26c5d9302160'
OUTPUT = ROOT / 'receipts.jsonl'
BROKER = 'https://cde.ucr.cjis.gov/LATEST/s3/signedurl'
HOST = 'cde-prd-data.s3.us-gov-east-1.amazonaws.com'
SAMPLES = {
    'arrest': 'master_files/asr/asr-2024.zip',
    'incident': 'nibrs/incident/2024/VT-2024.zip',
}
ROBOT_SOURCES = {
    'cde-robots': ('https://cde.ucr.cjis.gov/robots.txt', 'cde-robots.body'),
    'storage-robots': (f'https://{HOST}/robots.txt', 'storage-robots.body'),
}
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
BROKER_LIMIT = 100_000
TIMEOUT = 20
QUERY_LABEL = '[WITHHELD SIGNED QUERY]'
SAFE_HEADER_PATTERNS = {
    'Content-Length': r'[0-9]+',
    'Content-Range': r'bytes (?:0-0|\*)/[0-9]+',
    'Content-Type': r'[A-Za-z0-9.+-]+/[A-Za-z0-9.+-]+(?:; charset=[A-Za-z0-9-]+)?',
    'Accept-Ranges': r'bytes|none',
    'Last-Modified': r'[A-Za-z]{3}, [0-9]{2} [A-Za-z]{3} [0-9]{4} [0-9:]{8} GMT',
    'Date': r'[A-Za-z]{3}, [0-9]{2} [A-Za-z]{3} [0-9]{4} [0-9:]{8} GMT',
    'Age': r'[0-9]+',
}
CREDENTIAL_PATTERN = re.compile(rb'(?i)X-Amz-(?:Signature|Credential|Security-Token)\s*[=:%]|sk\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+')


class NoRedirect(HTTPRedirectHandler):
    """Do not forward any query to an unvalidated redirect destination."""

    def redirect_request(self, request, response, code, message, headers, destination):
        """Decline redirects and let the caller record the status only."""
        return None


def verify_robots():
    """Reuse checked same-host robots evidence; refuse all other hosts."""
    entries = {}
    for line in (PRIOR / 'requests.jsonl').read_text().splitlines():
        entry = json.loads(line)
        entries[entry['label']] = entry
    for label, (address, filename) in ROBOT_SOURCES.items():
        entry = entries[label]
        assert entry['url'] == address
        assert entry['status'] == 403
        assert entry['sha256'] == digest((PRIOR / filename).read_bytes())
        assert entry['time_utc']


def digest(body):
    """Return the SHA-256 of the response bytes."""
    return hashlib.sha256(body).hexdigest()


def record(event):
    """Write only prepared public evidence; never print raw request exceptions."""
    with OUTPUT.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(event, sort_keys=True) + '\n')
    print(event['product'], event['action'], event.get('status'), event.get('error_code'), flush=True)


def open_response(address, method, extra):
    """Open one request with no redirect or debug logging."""
    headers = {'User-Agent': AGENT, 'Accept-Encoding': 'identity'}
    headers.update(extra)
    request = Request(address, headers=headers, method=method)
    try:
        return build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
    except HTTPError as error:
        return error


def receipt(product, action, method, public_address):
    """Start a receipt using only the unsigned address or public path."""
    return dict(product=product, action=action, method=method, address=public_address,
                time_utc=datetime.now(timezone.utc).isoformat(), status=None)


def save_headers(response, event):
    """Keep only allowlisted headers whose values match narrow formats."""
    event['status'] = response.code
    event['headers'] = {}
    for name, pattern in SAFE_HEADER_PATTERNS.items():
        value = response.headers.get(name, '')
        if re.fullmatch(pattern, value):
            event['headers'][name] = value


def get_link(product, object_name):
    """Retain sanitized broker evidence and return the live link in memory."""
    address = BROKER + '?' + urlencode({'key': object_name})
    event = receipt(product, 'broker', 'GET', address)
    try:
        with open_response(address, 'GET', {'Cache-Control': 'no-cache'}) as response:
            save_headers(response, event)
            body = response.read(BROKER_LIMIT + 1)
        assert len(body) <= BROKER_LIMIT
        event.update(response_bytes=len(body), response_sha256=digest(body))
        if event['status'] != 200:
            event['error_code'] = 'broker_non_200_body_not_saved'
            return None
        payload = json.loads(body)
        assert list(payload) == [object_name]
        link = payload[object_name]
        parsed = urlsplit(link)
        assert parsed.scheme == 'https' and parsed.netloc == HOST
        assert parsed.path == '/' + object_name and parsed.query and not parsed.fragment
        raw_query = parsed.query.encode('ascii')
        assert body.count(raw_query) == 1
        public_body = body.replace(raw_query, QUERY_LABEL.encode(), 1)
        assert not CREDENTIAL_PATTERN.search(public_body)
        path = ROOT / f'{product}-broker.sanitized.json'
        path.write_bytes(public_body)
        event.update(saved_file=path.name, saved_bytes=len(public_body), saved_sha256=digest(public_body),
                     destination_host=HOST, destination_path=parsed.path, query=QUERY_LABEL,
                     redactions=1, redaction_method='Replace exact signed query bytes in the broker JSON. Original held only in memory.')
        return link
    except (URLError, OSError, TypeError, ValueError, UnicodeError, AssertionError) as error:
        event['error_code'] = type(error).__name__
        return None
    finally:
        record(event)


def archive_request(product, object_name, link, action, method, extra):
    """Check final headers or, only with verified size, save an original ZIP."""
    event = receipt(product, action, method, f'https://{HOST}/{object_name}')
    event.update(destination_host=HOST, destination_path='/' + object_name, query=QUERY_LABEL, request_headers=extra)
    try:
        with open_response(link, method, extra) as response:
            save_headers(response, event)
            if action == 'archive':
                length = int(event['headers'].get('Content-Length', '-1'))
                if response.code != 200 or not 0 < length <= MAX_BYTES:
                    event['error_code'] = 'archive_status_or_size_check_failed'
                else:
                    body = response.read(MAX_BYTES + 1)
                    assert len(body) == length
                    assert body.startswith(b'PK\x03\x04') and not CREDENTIAL_PATTERN.search(body)
                    path = ROOT / f'{product}-2024.zip'
                    path.write_bytes(body)
                    assert zipfile.is_zipfile(path)
                    event.update(saved_file=path.name, saved_bytes=len(body), saved_sha256=digest(body))
            elif response.code >= 400 and method == 'GET':
                # Retain only a restricted machine error code, not an XML error containing a signature.
                body = response.read(8193)
                event['error_body_prefix_bytes'] = len(body)
                if len(body) <= 8192:
                    event['error_body_sha256'] = digest(body)
                match = re.search(rb'<Code>([A-Za-z]{1,50})</Code>', body)
                if match:
                    event['error_code'] = match.group(1).decode('ascii')
    except (URLError, OSError, ValueError, AssertionError) as error:
        event['error_code'] = type(error).__name__
    record(event)
    return event


def probe(product, object_name):
    """Use HEAD first, then an explicit one-byte range if GET signing requires it."""
    link = get_link(product, object_name)
    if link is None:
        return
    headers = archive_request(product, object_name, link, 'headers', 'HEAD', {})
    size = None
    if headers['status'] == 200 and 'Content-Length' in headers['headers']:
        size = int(headers['headers']['Content-Length'])
    elif headers['status'] in (200, 403, 405):
        # A presigned GET can reject HEAD, because its signature binds the HTTP method.
        # Read only headers on success. If storage ignores Range, close before reading.
        ranged = archive_request(product, object_name, link, 'range_headers', 'GET', {'Range': 'bytes=0-0'})
        content_range = ranged.get('headers', {}).get('Content-Range', '')
        if ranged['status'] == 206 and content_range.startswith('bytes 0-0/'):
            size = int(content_range.split('/')[-1])
        elif ranged['status'] == 200 and 'Content-Length' in ranged['headers']:
            size = int(ranged['headers']['Content-Length'])
    if size is not None and 0 < size <= MAX_BYTES:
        archive_request(product, object_name, link, 'archive', 'GET', {})


def main():
    """Run the two separately authorized probes once."""
    verify_robots()
    assert not OUTPUT.exists()
    for product, object_name in SAMPLES.items():
        probe(product, object_name)


if __name__ == '__main__':
    main()
