"""Replay the five untested selector-confirmed HUD national schedules."""
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
from recover_fmr import BODIES, RECEIPTS, digest, fetch

ROOT = Path(__file__).resolve().parent
PREFIX = 'https://web.archive.org/web/'
SELECTOR_JOB = '20261210T035626Z-e35f6cf5-582c7266e064'
YEARS = (2018,)
PAUSE = 2


def main():
    """Use one dated lookup and at most one exact, same-attachment replay per year."""
    prior = ROOT.parent / SELECTOR_JOB
    routes = json.loads((prior / 'delivery-checks.json').read_bytes())['selector_verified_annual_routes']
    selector_receipt = json.loads((prior / 'receipts/selector-capture.json').read_bytes())
    selector = (prior / selector_receipt['body']).read_bytes()
    if digest(selector) != selector_receipt['sha256']:
        raise ValueError('Selector hash mismatch')
    old_addresses = {json.loads(path.read_bytes())['url'] for path in (prior / 'receipts').glob('*.json')}
    for route in routes:
        year = route['fiscal_year']
        if year not in YEARS:
            continue
        address = route['publisher_address']
        path = urlsplit(address).path
        if route['status'] != 'not attempted this batch' or f'href="{path}"'.encode().lower() not in selector.lower():
            raise ValueError(f'No untested selector-confirmed attachment for FY {year}')
        name = f'fy{year}-lookup'
        lookup = f'{PREFIX}{year - 1}1001000000id_/{address}'
        if lookup in old_addresses:
            raise ValueError('Prior request would be repeated')
        fetch(name, lookup)
        receipt = json.loads((RECEIPTS / f'{name}.json').read_bytes())
        if receipt['headers'].get('Retry-After') or receipt.get('status') in (403, 429):
            break
        target = receipt.get('reviewable_redirect', '')
        if receipt.get('status') == 200:
            print(f'FY {year}: lookup returned a body; validate it without replaying', flush=True)
        elif target != lookup and target not in old_addresses and re.fullmatch(re.escape(PREFIX) + r'[0-9]{14}id_/' + re.escape(address).replace('https://', 'https?://'), target):
            time.sleep(PAUSE)
            fetch(f'fy{year}-capture', target)
            replay = json.loads((RECEIPTS / f'fy{year}-capture.json').read_bytes())
            if replay['headers'].get('Retry-After') or replay.get('status') in (403, 429):
                break
        time.sleep(PAUSE)


if __name__ == '__main__':
    main()
