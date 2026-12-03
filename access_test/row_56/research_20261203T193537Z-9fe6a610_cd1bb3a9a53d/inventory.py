"""Record official LODES indexes, then derive a metadata-only inventory offline."""
import argparse
import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parent
EARLIER = ROOT.parent / 'research_20261203T022819Z-35c5d659_f745f545cc0e' / 'evidence'
EVIDENCE = ROOT / 'evidence'
ARCHIVE = 'https://lehd.ces.census.gov/data/lodes/'
CURRENT = ARCHIVE + 'LODES8/'
PRIOR = ARCHIVE + 'LODES7/'
CURRENT_PRODUCT = 'LODES8'
ROBOTS = 'https://lehd.ces.census.gov/robots.txt'
AGENT = 'SubstanceNet-collector (research dataset; University of Missouri-Kansas City)'
MAX_BYTES = 10_000_000
TIMEOUT = 8
INTERVAL = 2
HEADERS = ('Content-Type', 'Content-Length', 'Last-Modified', 'Retry-After', 'Content-Encoding')
SECRET = re.compile(rb'\bsk\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|(?:AKIA|ASIA)[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{25,}|(?i:x-amz-signature|x-goog-signature)=[0-9a-fA-F]{20,}')
INDEX_NAME = re.compile(rb'alt="\[DIR\]".*?href="([a-z]{2})/"')
ROW = re.compile(rb'href="([^"/]+)">[^<]*</a></td><td align="right">\s*([0-9-]+ [0-9:]+)\s*</td><td align="right">\s*([.0-9]+[KMG]?)\s*</td>')
OD_FILE = re.compile(r'([a-z]{2})_od_(aux|main)_(JT0[0-5])_(\d{4})\.csv\.gz')
SCOPE_YEARS = range(2017, 2026)
EXPECTED_WORKPLACES = set('ak al ar az ca co ct dc de fl ga hi ia id il in ks ky la ma md me mi mn mo ms mt nc nd ne nh nj nm nv ny oh ok or pa pr ri sc sd tn tx ut va vt wa wi wv wy'.split())
SCALE = {'K': 1024, 'M': 1024**2, 'G': 1024**3}


class NoRedirect(HTTPRedirectHandler):
    """Do not follow a redirect to an unreviewed URL."""

    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def now():
    """Return a timezone-aware request time."""
    return datetime.now(timezone.utc)


def read_receipt(directory, label, address=None):
    """Read a receipt and verify the unchanged response when present."""
    receipt_path = directory / f'{label}.json'
    receipt = json.loads(receipt_path.read_text())
    if address and receipt['address'] != address:
        raise ValueError(f'Unexpected address for {label}')
    if 'saved' not in receipt:
        return receipt, None
    body = (directory / receipt['saved']).read_bytes()
    if (len(body) != receipt['bytes'] or len(body) > MAX_BYTES or
            hashlib.sha256(body).hexdigest() != receipt['sha256'] or SECRET.search(body)):
        raise ValueError(f'Response check failed for {label}')
    return receipt, body


def workplaces():
    """Derive the state roster from the prior verified Census directory."""
    receipt, body = read_receipt(EARLIER, 'lodes8', CURRENT)
    states = {match.decode() for match in INDEX_NAME.findall(body)} - {'us'}
    if receipt['status'] != 200 or states != EXPECTED_WORKPLACES:
        raise ValueError('Root index workplace roster changed')
    return sorted(states)


def fetch(label, address, method):
    """Retrieve only an index/PDF or a HEAD; save receipt even on an error."""
    if method != 'HEAD' and not address.endswith(('/', '.pdf', '/version.txt')):
        raise ValueError('The inventory program cannot download OD data')
    if not address.startswith(ARCHIVE) or '?' in address:
        raise ValueError('Unexpected archive URL')
    robots_receipt, robots_body = read_receipt(EARLIER, 'lehd-robots', ROBOTS)
    if robots_receipt['status'] != 200:
        raise ValueError('Expected previously verified LEHD robots')
    parser = RobotFileParser()
    parser.parse(robots_body.decode().splitlines())
    if not parser.can_fetch('SubstanceNet-collector', address):
        raise ValueError('LEHD robots blocks this address')
    delay = max(INTERVAL, parser.crawl_delay('SubstanceNet-collector') or 0)
    rate = parser.request_rate('SubstanceNet-collector')
    if rate:
        delay = max(delay, rate.seconds / rate.requests)
    EVIDENCE.mkdir(exist_ok=True)
    output = EVIDENCE / f'{label}.json'
    if output.exists():
        raise ValueError('Refusing to overwrite request receipt')
    for existing in sorted(EVIDENCE.glob('*.json')):
        requested = datetime.fromisoformat(json.loads(existing.read_text())['utc'])
        time.sleep(max(0, delay - (now() - requested).total_seconds()))
    receipt = {'method': method, 'address': address, 'utc': now().isoformat(), 'user_agent': AGENT}
    try:
        request = Request(address, method=method,
                          headers={'User-Agent': AGENT, 'Accept-Encoding': 'identity'})
        try:
            response = build_opener(NoRedirect()).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            response = error
        with response:
            receipt['status'] = response.code
            receipt['headers'] = {}
            for header in HEADERS:
                value = response.headers.get(header)
                if value is not None and not SECRET.search(value.encode()):
                    receipt['headers'][header] = value
            if method != 'HEAD':
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES or SECRET.search(body):
                    raise ValueError('Over-cap response or credential match; not retained')
                filename = f'{label}.response'
                (EVIDENCE / filename).write_bytes(body)
                receipt.update(saved=filename, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
    except (ValueError, URLError, OSError) as error:
        receipt['error'] = str(error)
    finally:
        output.write_text(json.dumps(receipt, indent=2) + '\n')
        print(label, receipt.get('status'), receipt.get('bytes'), receipt.get('error'), flush=True)
    if receipt.get('status') in {429, 503} or 'Retry-After' in receipt.get('headers', {}):
        raise RuntimeError('Stopped batch for host throttling or maintenance')


def index(state):
    """Reuse listed existing receipts before looking for a new capture."""
    label = f'lodes8-{state}-od'
    for directory in (EARLIER, EVIDENCE):
        path = directory / f'{label}.json'
        if path.is_file():
            return path
    return None


def capture(max_count):
    """Capture a bounded, serial batch of as-yet-unrequested indexes."""
    missing = [state for state in workplaces() if index(state) is None]
    for state in missing[:max_count]:
        fetch(f'lodes8-{state}-od', f'{CURRENT}{state}/od/', 'GET')


def displayed_size(display):
    """Distinguish exact byte displays from rounded binary-unit displays."""
    if display.isdecimal():
        return int(display), 'directory_integer_bytes'
    return int(round(Decimal(display[:-1]) * SCALE[display[-1]])), 'directory_rounded_estimate'


def parse_index(body, state, index_url):
    """Check title and extract all recognized OD assets with adjacent size metadata."""
    title = f'<title>Index of /data/lodes/{CURRENT_PRODUCT}/{state}/od</title>'.encode()
    if title not in body:
        raise ValueError(f'Unexpected Census index title for {state}')
    listing = {}
    for filename_bytes, modified_bytes, display_bytes in ROW.findall(body):
        filename = filename_bytes.decode()
        if filename in listing:
            raise ValueError(f'Duplicate {filename}')
        listing[filename] = modified_bytes.decode(), display_bytes.decode()
    all_hrefs = re.findall(rb'href="([^"/]+\.csv\.(?:gz|sha256sum))"', body)
    if {name.decode() for name in all_hrefs} - listing.keys():
        raise ValueError(f'Unparsed file row in {state}')
    for filename, (modified, display) in listing.items():
        match = OD_FILE.fullmatch(filename)
        if filename.endswith('.csv.gz') and not match:
            raise ValueError(f'Unexpected OD archive filename: {filename}')
        if not match or int(match[4]) not in SCOPE_YEARS:
            continue
        if match[1] != state:
            raise ValueError(f'Wrong state: {filename}')
        bytes_value, size_basis = displayed_size(display)
        checksum_filename = filename[:-3] + '.sha256sum'
        yield {'workplace': state, 'year': int(match[4]), 'part': match[2], 'job_type': match[3],
               'filename': filename, 'url': index_url + filename,
               'checksum_url': index_url + checksum_filename if checksum_filename in listing else '',
               'index_modified': modified, 'display_size': display, 'bytes': bytes_value,
               'size_basis': size_basis}


def build():
    """Derive one reproducible inventory and one state-level receipt crosswalk."""
    assets = []
    state_receipts = []
    for state in workplaces():
        receipt_path = index(state)
        if receipt_path is None:
            state_receipts.append({'workplace': state, 'status': 'not requested'})
            continue
        url = f'{CURRENT}{state}/od/'
        receipt, body = read_receipt(receipt_path.parent, receipt_path.stem, url)
        row = {'workplace': state, 'status': receipt.get('status'), 'url': url,
               'utc': receipt['utc'], 'receipt': str(receipt_path.relative_to(ROOT.parent)),
               'sha256': receipt.get('sha256'), 'error': receipt.get('error')}
        if receipt.get('status') == 200 and body is not None:
            found = list(parse_index(body, state, url))
            assets.extend(found)
            row['asset_count'] = len(found)
        state_receipts.append(row)
    by_url = {asset['url']: asset for asset in assets}
    for directory, pattern in ((EARLIER, 'ca-2024.json'), (EARLIER, 'wy-2024.json'), (EVIDENCE, 'head-*.json')):
        for path in sorted(directory.glob(pattern)):
            receipt, body = read_receipt(directory, path.stem)
            asset = by_url[receipt['address']]
            if receipt.get('status') != 200:
                continue
            if receipt['method'] == 'GET' and body is not None:
                asset.update(bytes=len(body), size_basis='previously_measured_test_body')
            elif receipt['headers'].get('Content-Length', '').isdecimal():
                asset.update(bytes=int(receipt['headers']['Content-Length']), size_basis='head_content_length')
    assets.sort(key=lambda asset: (asset['year'], asset['filename']))
    if not assets or len(by_url) != len(assets):
        raise ValueError('Empty inventory or duplicate URLs')
    with (ROOT / 'lodes8-od-inventory.csv').open('w', newline='') as output:
        writer = csv.DictWriter(output, list(assets[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(assets)
    (ROOT / 'workplace-receipts.json').write_text(json.dumps(state_receipts, indent=2) + '\n')
    print('Indexes with records:', sum('asset_count' in row for row in state_receipts),
          'files listed:', len(assets), 'estimated bytes:', sum(asset['bytes'] for asset in assets))


def main():
    """Run inventory-only operations selected explicitly at the command line."""
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capture', type=int, default=0)
    cli.add_argument('--preceding-metadata', action='store_true')
    cli.add_argument('--head-top', type=int, default=0)
    args = cli.parse_args()
    if args.capture:
        capture(args.capture)
    if args.preceding_metadata:
        fetch('lodes72-technical', PRIOR + 'LODESTechDoc7.2.pdf', 'GET')
        fetch('lodes7-ca-od', PRIOR + 'ca/od/', 'GET')
    if args.head_top:
        with (ROOT / 'lodes8-od-inventory.csv').open(newline='') as inventory:
            ranked = sorted(csv.DictReader(inventory), key=lambda asset: int(asset['bytes']), reverse=True)
        for asset in ranked[:args.head_top]:
            if asset['size_basis'] == 'directory_rounded_estimate':
                fetch(f'head-{asset["filename"]}', asset['url'], 'HEAD')
    build()


if __name__ == '__main__':
    main()
