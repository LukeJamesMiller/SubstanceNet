"""Verify the private HRSA pass without contacting the publisher."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from hrsa_probe import ASSIGNED_CREDENTIAL, CREDENTIAL, FORM_TOKEN, MARKER, scan

ROOT = Path(__file__).resolve().parent
REPOSITORY = Path('/home/substancenet/SubstanceNet')
ALLOWED_HOST_PREFIXES = ('https://data.hrsa.gov/', 'https://www.hrsa.gov/')


def check_receipts():
    """Check saved response bytes and verify exactly the disclosed redactions."""
    outcome = Counter()
    redaction_total = 0
    for receipt in sorted((ROOT / 'requests').glob('*.json')):
        encoded_receipt = receipt.read_bytes()
        assert scan(encoded_receipt) == 0, receipt.name
        record = json.loads(encoded_receipt)
        assert record['address'].startswith(ALLOWED_HOST_PREFIXES), receipt.name
        outcome[str(record.get('status', record.get('error')))] += 1
        if 'body_path' not in record:
            assert 'error' in record, receipt.name
            continue
        response = (ROOT / record['body_path']).read_bytes()
        assert scan(response) == 0, receipt.name
        if 'redaction_count' not in record:
            assert (len(response), sha256(response).hexdigest()) == (record['bytes'], record['sha256']), receipt.name
            continue
        original_path = ROOT / 'private_quarantine' / record['quarantine'] / f'{receipt.stem}.original'
        assert original_path.stat().st_mode & 0o077 == 0, receipt.name
        original = original_path.read_bytes()
        assert (len(original), sha256(original).hexdigest()) == (record['bytes'], record['sha256']), receipt.name
        values = {match[0] for match in CREDENTIAL.finditer(original)}
        values.update(match[1] for match in ASSIGNED_CREDENTIAL.finditer(original))
        values.update(match[1] for match in FORM_TOKEN.finditer(original))
        redacted = original
        count = 0
        for value in sorted(values, key=len, reverse=True):
            count += redacted.count(value)
            redacted = redacted.replace(value, MARKER)
        assert count == record['redaction_count'] and redacted == response, receipt.name
        assert (len(response), sha256(response).hexdigest()) == (record['sanitized_bytes'], record['sanitized_sha256']), receipt.name
        redaction_total += count
    assert outcome == {'200': 11, '404': 1, '403': 1, 'The read operation timed out': 2}, outcome
    print('Verified', sum(outcome.values()), 'receipts:', dict(outcome))
    print('All saved bodies and original/sanitized hashes and lengths verified;', redaction_total, 'credential occurrences redacted.')


def check_route_evidence():
    """Verify the positive route findings against the saved publisher replies."""
    evidence = ROOT / 'evidence'
    product = next(evidence.glob('product-filter.*')).read_text()
    assert '12/9/2026' in product and 'Daily' in product
    address_prefix = '/DataDownload/DD_Files/Health_Center_Service_Delivery_and_LookAlike_Sites'
    for suffix in ('.csv', '.xlsx', '_Data_Download_Metadata.xlsx'):
        assert address_prefix + suffix in product
    dashboard = next(evidence.glob('health-sites-dashboard.*')).read_text()
    assert '12/09/2026' in dashboard
    report = next(evidence.glob('sites-by-state-interface.*')).read_text()
    assert "'stateFipsCd': stateSelection" in report and '/FQHCs/GetAsofDate' in report
    prior_record = next((REPOSITORY / 'access_test' / 'row_28').glob('research_*'))
    gis_layer = json.loads((prior_record / 'evidence' / 'gis-layer.body').read_text())
    assert gis_layer['isDataArchived'] is False and gis_layer['isDataVersioned'] is False
    guide = (ROOT / 'private_quarantine' / 'web-guide.txt').read_bytes()
    assert scan(guide) == 0 and b'GetHealthCentersAroundALocation' in guide and b'GetHealthCentersByArea' in guide
    print('Current-date portal and dashboard, state-only report interface, GIS archive flags, and locally extracted API text verified.')


if __name__ == '__main__':
    check_receipts()
    check_route_evidence()
