"""Recover HRSA site inventories for years absent between the two registered files."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

from validate_hrsa_original import validate_original

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'collection_records/hrsa-sites/archive-recovery'
REGISTERED = ROOT / 'snapshots/first-2025-12/row_28'
POLICIES = {'robots-wayback': 'robots-wayback-response.txt',
            'ia-terms-metadata': 'ia-terms-metadata-response.json',
            'cdx-csv': 'cdx-csv-response.json', 'cdx-xlsx': 'cdx-xlsx-response.json'}
CAPTURES = {'20220429160614': 'csv', '20230322144005': 'csv', '20240602031507': 'csv',
            '20220121165227': 'xlsx'}


def prepare(workspace):
    """Use the existing no-redirect requester with a private persistent receipt directory."""
    spec = importlib.util.spec_from_file_location('hrsa_archive', EVIDENCE / 'hrsa_archive.py')
    archive = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(archive)
    archive.WORKSPACE = workspace.resolve()
    archive.RECEIPTS = archive.WORKSPACE / 'receipts'
    archive.QUARANTINE = archive.WORKSPACE / 'private_quarantine'
    archive.TIMEOUT = 60  # Socket inactivity, not a total transfer deadline.
    for directory in (archive.RECEIPTS, archive.QUARANTINE):
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    for label, filename in POLICIES.items():
        receipt = (EVIDENCE / f'{label}.json').read_bytes()
        digest = hashlib.sha256((EVIDENCE / filename).read_bytes()).hexdigest()
        if digest != json.loads(receipt)['sha256']:
            raise ValueError(f'Invalid saved evidence: {label}')
        (archive.RECEIPTS / f'{label}.json').write_bytes(receipt)
    sidecar = json.loads(next(REGISTERED.glob('*.csv.sidecar.json')).read_text())
    for filename, digest in sidecar['terms_file'].items():
        if hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() != digest:
            raise ValueError('Saved terms hash mismatch')
    return archive


def recover(workspace, capture):
    """Verify the archived body against the indexed publisher capture and its internal date."""
    archive = prepare(workspace)
    file_format = CAPTURES[capture]
    header, *entries = json.loads((EVIDENCE / POLICIES['cdx-' + file_format]).read_text())
    matching = [dict(zip(header, fields, strict=True)) for fields in entries if fields[0] == capture]
    entry, = matching
    address = f"https://web.archive.org/web/{capture}id_/{entry['original']}"
    name = 'sites-' + capture
    receipt_path = archive.RECEIPTS / (name + '.json')
    if not receipt_path.exists():
        archive.fetch(name, address, 'robots-wayback', ('ia-terms-metadata',), payload=True)
    receipt = json.loads(receipt_path.read_text())
    if receipt['url'] != address or not receipt['complete'] or receipt.get('http_status') != 200:
        raise RuntimeError(f"No complete HTTP 200 payload; see {receipt_path}")
    profile = validate_original(archive.WORKSPACE / receipt['body'], file_format,
                                int(receipt['headers']['X-Archive-Orig-Content-Length']), entry['digest'], capture)
    if profile['sha256'] != receipt['sha256'] or profile['scope'] != 'in scope':
        raise ValueError('Capture failed local integrity or period check')
    (workspace / (name + '-profile.json')).write_text(json.dumps(profile, indent=2) + '\n')
    print(profile['internal_refresh_date'], profile['rows'], profile['bytes'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path)
    parser.add_argument('capture', choices=CAPTURES)
    args = parser.parse_args()
    recover(args.workspace, args.capture)
