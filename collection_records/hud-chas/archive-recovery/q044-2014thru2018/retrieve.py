#!/usr/bin/env python3
"""Retrieve one indexed CHAS publisher capture into private quarantine."""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import hrsa_archive

EDITION = '2014thru2018'
PUBLISHER = 'https://www.huduser.gov/portal/datasets/cp/'
TERMS = ('ia-terms-metadata',)


def run():
    """Verify the index receipt and use HTTPS identity replay of the exact indexed original."""
    receipt_path = hrsa_archive.RECEIPTS / f'available-{EDITION}.json'
    receipt = json.loads(receipt_path.read_text())
    raw = Path(receipt['body']).read_bytes()
    assert receipt['complete'] and receipt['http_status'] == 200
    assert receipt['bytes'] == len(raw) and receipt['sha256'] == hashlib.sha256(raw).hexdigest()
    index = json.loads(raw)
    publisher_file = f'{PUBLISHER}{EDITION}-050-csv.zip'
    assert index['url'] == publisher_file
    closest = index['archived_snapshots']['closest']
    stamp = closest['timestamp']
    assert closest['available'] and closest['status'] == '200' and re.fullmatch(r'[0-9]{14}', stamp)
    archived = urlsplit(closest['url'])
    assert archived.hostname == 'web.archive.org' and archived.path == f'/web/{stamp}/{publisher_file}'
    hrsa_archive.TIMEOUT = 45
    identity = f'https://web.archive.org/web/{stamp}id_/{publisher_file}'
    hrsa_archive.fetch(f'chas-county-{EDITION}-get', identity, 'robots-wayback', TERMS, payload=True)


if __name__ == '__main__':
    run()
