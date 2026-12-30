"""Verify the Q-026 preserved response and report the sample's original text fields."""
import csv
from hashlib import sha256
from io import StringIO
import json
import sys

from test_dc_county import DIRECTORY, LABEL, PRIOR_PROBE_DIRECTORY, REQUEST_URL

PREVIOUS_EVIDENCE = DIRECTORY.parent / 'research_20261203T022819Z-35c5d659_52da2aba29f6' / 'evidence'
FOLLOW_UP_EVIDENCE = PRIOR_PROBE_DIRECTORY / 'evidence'
REUSED_RECEIPTS = (
    (PREVIOUS_EVIDENCE, 'svi2-robots'),
    (PREVIOUS_EVIDENCE, 'download-page'),
    (PREVIOUS_EVIDENCE, 'inventory-script'),
    (FOLLOW_UP_EVIDENCE, 'county-selector'),
    (FOLLOW_UP_EVIDENCE, 'documentation-2022-standard'),
    (FOLLOW_UP_EVIDENCE, 'ornl-portal-script'),
    (FOLLOW_UP_EVIDENCE, 'ornl-usa-2021-day'),
)
POLICY_BODY = DIRECTORY.parents[1] / 'row_14' / 'evidence' / 'notice-rights.txt'
EXPECTED_COLUMN_COUNT = 158
EXPECTED_ROW_VALUES = {
    'ST': '11', 'STATE': 'District of Columbia', 'ST_ABBR': 'DC',
    'STCNTY': '11001', 'COUNTY': 'District of Columbia', 'FIPS': '11001',
    'RPL_THEME1': '0.0', 'RPL_THEME2': '0.0', 'RPL_THEME3': '0.0', 'RPL_THEME4': '0.0',
    'RPL_THEMES': '0.0', 'E_TOTPOP': '670587', 'E_DAYPOP': '1128364',
    'M_GROUPQ': '-555555555', 'MP_GROUPQ': '100.0',
}


def verify_receipt(receipt_path, body_path, address_field, time_field):
    """Confirm the saved response matches the recorded provenance and size cap."""
    receipt = json.loads(receipt_path.read_bytes())
    body = body_path.read_bytes()
    assert receipt[address_field].startswith('https://') and receipt[time_field]
    assert sha256(body).hexdigest() == receipt['sha256'], receipt_path.name
    assert len(body) == receipt['bytes'] <= 10_000_000, receipt_path.name
    return receipt, body


def main():
    """Check current and reused evidence receipts, CSV structure, and literal sample values."""
    sys.path.insert(0, str(PRIOR_PROBE_DIRECTORY))
    from probe import SECRET, WEBSITE_PATTERN

    evidence = DIRECTORY / 'evidence'
    assert len(list(evidence.glob('*.request.json'))) == 1
    receipt, body = verify_receipt(evidence / f'{LABEL}.request.json', evidence / f'{LABEL}.body',
                                  'url', 'retrieved_at_utc')
    assert receipt['url'] == REQUEST_URL and receipt['method'] == 'GET' and receipt['status'] == 200
    assert receipt['headers']['Content-Type'] == 'text/csv'
    assert int(receipt['headers']['Content-Length']) == len(body)
    assert receipt['credential_pattern_matches'] == 0
    assert body.startswith(b'\xef\xbb\xbf') and body.count(b'\r\n') == 2

    for reused_directory, reused_label in REUSED_RECEIPTS:
        verify_receipt(reused_directory / f'{reused_label}.request.json',
                       reused_directory / f'{reused_label}.body', 'url', 'retrieved_at_utc')
    verify_receipt(POLICY_BODY.with_suffix('.txt.json'), POLICY_BODY, 'address', 'utc')

    # Parse a separate in-memory representation; never rewrite the original response.
    records = list(csv.reader(StringIO(body.decode('utf-8-sig'), newline=''), strict=True))
    assert len(records) == 2  # One header and one District of Columbia county-equivalent record.
    columns, values = records
    assert len(columns) == len(values) == len(set(columns)) == EXPECTED_COLUMN_COUNT
    row = dict(zip(columns, values, strict=True))
    assert {key: row[key] for key in EXPECTED_ROW_VALUES} == EXPECTED_ROW_VALUES
    assert '' not in values and '-999' not in values
    assert {key: value for key, value in row.items() if value.startswith('-')} == {'M_GROUPQ': '-555555555'}
    for artifact in DIRECTORY.rglob('*'):
        if artifact.is_file():
            content = artifact.read_bytes()
            assert not SECRET.search(content) and not WEBSITE_PATTERN.search(content), artifact.name
    print(f'Checks passed: 1 current and {len(REUSED_RECEIPTS) + 1} reused receipts, including hashes and cap.')
    print(f'CSV: {len(body)} bytes, 1 row, {len(columns)} unique columns, UTF-8 BOM and CRLF intact.')
    print('Exact text values verified. No blank or -999 cells; M_GROUPQ alone is -555555555.')
    print('No configured credential-pattern matches in new artifacts.')


if __name__ == '__main__':
    main()
