"""Check only the January 2026 county CSV headers under Q-023."""

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

HERE = Path(__file__).resolve().parent
ACCESS_TEST = HERE.parents[1]
PRIOR = HERE.parent / 'research_20261203T022819Z-35c5d659_408bb756f286' / 'evidence'
ROW_53 = ACCESS_TEST / 'row_53'
BROKER_ROBOTS = ROW_53 / 'research_20261203T022819Z-35c5d659_dd1b5a43bce0/evidence/hdx-robots.json'
STORAGE_ROBOTS = ROW_53 / 'research_20261203T193537Z-9fe6a610_aeed8d4d4d9f/evidence/storage-robots.json'
PACKAGE_ADDRESS = 'https://data.humdata.org/api/3/action/package_show?id=social-connectedness-index'
DATASET = 'e9988552-74e4-4ff4-943f-c782ac8bca87'
RESOURCE = '97dc352f-c9c5-47d6-a6ef-88709e14006c'
BROKER = 'data.humdata.org'
STORAGE = 's3.us-east-1.amazonaws.com'
FILENAME = 'us_counties.csv'
PUBLIC_ADDRESS = f'https://{BROKER}/dataset/{DATASET}/resource/{RESOURCE}/download/{FILENAME}'
OBJECT_PATH = f'/hdx-production-filestore/resources/{RESOURCE}/{FILENAME}'
EXPECTED_SIZE = 245_352_210
USER_AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
TIMEOUT = 20
REDIRECT_STATUSES = {301, 302, 303, 307, 308}
SAFE_MEDIA_TYPES = {'application/octet-stream', 'application/xml', 'application/csv',
                    'text/csv', 'text/html', 'text/plain', 'text/xml', 'binary/octet-stream'}
WITHHELD = '[signed query withheld]'


class NoRedirect(HTTPRedirectHandler):
    """Require the caller to check the redirect before requesting its target."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        """Decline library-managed redirects, which could change the request method."""
        return None


def verified_body(receipt_path, address, status):
    """Validate saved documentation without requesting it again."""
    receipt = json.loads(receipt_path.read_text())
    assert receipt['address'] == address and receipt['status'] == status
    assert datetime.fromisoformat(receipt['retrieved_utc']).utcoffset() == timezone.utc.utcoffset(None)
    content = (receipt_path.parent / receipt['body']).read_bytes()
    assert len(content) == receipt['bytes'] <= 10_000_000
    assert sha256(content).hexdigest() == receipt['sha256']
    return content


def check_prerequisites():
    """Confirm the license, resource identity and same-host robots evidence."""
    package = json.loads(verified_body(PRIOR / 'hdx-package.json', PACKAGE_ADDRESS, 200))['result']
    assert package['license_title'] == 'Public Domain / No restrictions (CC0)'
    resources = [item for item in package['resources'] if item['id'] == RESOURCE]
    assert len(resources) == 1
    assert resources[0]['url'] == PUBLIC_ADDRESS and int(resources[0]['size']) == EXPECTED_SIZE
    assert resources[0]['format'].lower() == 'csv'
    assert not verified_body(BROKER_ROBOTS, f'https://{BROKER}/robots.txt', 202)
    # Under Q-002, this 4xx response imposes no robots rule on the same storage origin.
    verified_body(STORAGE_ROBOTS, f'https://{STORAGE}/robots.txt', 403)


def request_head(address, receipt):
    """Return only a transient redirect; never read a response body or log a URL exception."""
    receipt.update(method='HEAD', retrieved_utc=datetime.now(timezone.utc).isoformat(),
                   status=None, body=None, bytes=None, sha256=None)
    try:
        request = Request(address, method='HEAD', headers={
            'User-Agent': USER_AGENT, 'Accept-Encoding': 'identity', 'Cache-Control': 'no-cache',
        })
        try:
            response = build_opener(NoRedirect).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.status
            # Do not persist arbitrary headers; they can reflect signed query material.
            media = response.headers.get('Content-Type', '').split(';', 1)[0].strip().lower()
            length = response.headers.get('Content-Length', '')
            if media in SAFE_MEDIA_TYPES:
                receipt['media_type'] = media
            if length.isascii() and length.isdecimal() and len(length) <= 12:
                receipt['reported_content_length'] = int(length)
            return response.headers.get('Location')
    except (OSError, URLError, ValueError) as error:
        receipt['error'] = type(error).__name__
        return None


def save_receipt(filename, receipt):
    """Write the filtered receipt before attempting the next request."""
    with (HERE / filename).open('x') as output:
        json.dump(receipt, output, indent=2)
        output.write('\n')
    print(filename, receipt['status'], flush=True)


def target_matches(location):
    """Allow only the previously identified HTTPS object and a nonempty query."""
    try:
        target = urlsplit(location or '')
    except ValueError:
        return False
    return (target.scheme == 'https' and target.netloc == STORAGE and target.path == OBJECT_PATH
            and bool(target.query) and not target.fragment)


def main():
    """Verify existing policy evidence, run the HEADs and record their outcomes."""
    check_prerequisites()
    print('Verified package license, resource identity and both robots receipts.', flush=True)
    assert not (HERE / 'broker-head.json').exists() and not (HERE / 'storage-head.json').exists()
    broker_receipt = {'address': PUBLIC_ADDRESS}
    location = request_head(PUBLIC_ADDRESS, broker_receipt)
    permitted = broker_receipt['status'] in REDIRECT_STATUSES and target_matches(location)
    if permitted:
        broker_receipt.update(destination_host=STORAGE, destination_path=OBJECT_PATH,
                              query=WITHHELD)
    elif broker_receipt['status'] in REDIRECT_STATUSES:
        broker_receipt['note'] = 'Unexpected redirect withheld and not followed.'
    save_receipt('broker-head.json', broker_receipt)
    if permitted:
        storage_receipt = {'public_request': PUBLIC_ADDRESS, 'destination_host': STORAGE,
                           'destination_path': OBJECT_PATH, 'query': WITHHELD}
        request_head(location, storage_receipt)
        save_receipt('storage-head.json', storage_receipt)


if __name__ == '__main__':
    main()
