"""Check the Q-021 request ledger and retained documentation offline."""

from datetime import datetime, timedelta
from hashlib import sha256
import json
from urllib.parse import urlsplit

from probe_documents import BUCKET, CREDENTIAL, DOCUMENTS, EVIDENCE, HERE, LIMIT, PACKAGE
from probe_documents import STORAGE, WITHHELD, check_package_rules, rules_allow

EXPECTED_RECEIPTS = {'storage-robots', 'license-public', 'license-destination',
                     'readme-public', 'readme-destination'}
EXPECTED_LICENSE = (
    'Redistribution of the Dataset (or any portion of) must include and be subject to this License.',
    'that could lead to the identification of any individual.',
)
EXPECTED_README = (
    '5-digit county FIPS code.', 'as of May 28, 2022', 'Minimum Cell Size Restrictions',
    'Please cite the following two publications as the source of the data:',
)


def read_receipts():
    """Check UTC, required fields, hash format, file identity, and byte caps."""
    receipts = {}
    for path in EVIDENCE.glob('*.json'):
        receipt = json.loads(path.read_text())
        timestamp = datetime.fromisoformat(receipt['retrieved_utc'])
        assert timestamp.utcoffset() == timedelta(0)
        assert receipt['method'] == 'GET'
        assert 0 <= receipt['bytes'] <= LIMIT
        assert len(bytes.fromhex(receipt['sha256'])) == 32
        assert not urlsplit(receipt.get('address') or receipt['public_request']).query
        name = receipt.get('body')
        if name:
            content = (EVIDENCE / name).read_bytes()
            assert len(content) == receipt['bytes']
            assert sha256(content).hexdigest() == receipt['sha256']
        receipts[path.stem] = receipt
    assert set(receipts) == EXPECTED_RECEIPTS
    return receipts


def check_sequence(receipts):
    """Verify robots preceded both destinations and that only documentation was requested."""
    robots = receipts['storage-robots']
    assert robots['address'] == f'https://{STORAGE}/robots.txt'
    assert robots['status'] == 403
    assert rules_allow(robots['status'], (EVIDENCE / robots['body']).read_bytes())
    for label, (identifier, filename) in DOCUMENTS.items():
        public = receipts[f'{label}-public']
        destination = receipts[f'{label}-destination']
        assert public['address'] == f'{PACKAGE}{identifier}/download/{filename}'
        assert public['address'] == destination['public_request']
        assert robots['retrieved_utc'] < public['retrieved_utc'] < destination['retrieved_utc']
        assert public['status'] == 302 and 'body' not in public
        for receipt in (public, destination):
            assert receipt['query'] == WITHHELD
            assert receipt['destination_host'] == STORAGE
            assert receipt['destination_path'] == f'{BUCKET}{identifier}/{filename}'
        assert destination['status'] == 200 and destination['media_type'] == 'application/pdf'
        assert (EVIDENCE / destination['body']).read_bytes().startswith(b'%PDF-')


def main():
    """Check retained bodies and text extracts without making more requests."""
    check_package_rules()
    receipts = read_receipts()
    check_sequence(receipts)
    for label, phrases in (('license', EXPECTED_LICENSE), ('readme', EXPECTED_README)):
        text = (EVIDENCE / f'{label}.extract.txt').read_text()
        for phrase in phrases:
            assert phrase in text
    paths = [path for path in HERE.rglob('*') if path.is_file()]
    for path in paths:
        matches = set(CREDENTIAL.findall(path.read_bytes()))
        if path.name == 'probe_documents.py':
            # The probe defines the two challenge indicators as literal patterns.
            matches -= {b'_cf_chl' + b'_opt', b'__cf_chl' + b'_tk'}
        assert not matches, f'Credential marker in {path.name}'
    print(f'Passed: {len(receipts)} receipts; three retained body hashes; two parsed PDFs; '
          f'robots sequence; zero county CSV requests; {len(paths)} public files scanned.')


if __name__ == '__main__':
    main()
