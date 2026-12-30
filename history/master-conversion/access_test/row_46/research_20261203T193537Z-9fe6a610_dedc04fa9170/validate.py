"""Verify local Q-019 receipts and inspect the original Vermont ZIP without extracting it."""
import csv
from datetime import datetime
import io
import json
import re
import sys
import zipfile

# Keep this read-only check from creating a bytecode artifact.
sys.dont_write_bytecode = True
from test_signed_links import CREDENTIAL_PATTERN, HOST, MAX_BYTES, OUTPUT, QUERY_LABEL, ROOT, SAMPLES, digest, verify_robots

INCIDENT_ZIP = ROOT / 'incident-2024.zip'
RECEIPT_COUNT = 7
ARCHIVE_SIZES = {'arrest': 39_597_251, 'incident': 1_830_410}
EXPECTED_DRUG_FIELDS = ['data_year', 'suspected_drug_type_id', 'property_id', 'est_drug_qty',
                        'drug_measure_type_id', 'nibrs_suspected_drug_id']
EXTRA_CREDENTIAL_PATTERN = re.compile(rb'(?i)(?:AWSAccessKeyId|[?&]Signature|[?&]api_key)=|(?:AKIA|ASIA)[0-9A-Z]{16}')


def check_receipts():
    """Match all receipts to verified local artifacts or explicit header-only requests."""
    records = [json.loads(line) for line in OUTPUT.read_text().splitlines()]
    assert len(records) == RECEIPT_COUNT
    receipt_index = {}
    for entry in records:
        product = entry['product']
        object_path = '/' + SAMPLES[product]
        assert entry['destination_host'] == HOST
        assert entry['destination_path'] == object_path
        assert entry['query'] == QUERY_LABEL
        assert datetime.fromisoformat(entry['time_utc']).utcoffset().total_seconds() == 0
        key = (product, entry['action'])
        assert key not in receipt_index and 'error_code' not in entry
        receipt_index[key] = entry
        if 'saved_file' in entry:
            saved = (ROOT / entry['saved_file']).read_bytes()
            assert 0 < len(saved) == entry['saved_bytes'] <= MAX_BYTES
            assert digest(saved) == entry['saved_sha256']
        if entry['action'] == 'broker':
            assert entry['status'] == 200 and entry['redactions'] == 1
            assert entry['response_bytes'] > entry['saved_bytes']
            assert entry['response_sha256'] != entry['saved_sha256']
            assert re.fullmatch(r'[0-9a-f]{64}', entry['response_sha256'])
            assert json.loads(saved) == {object_path[1:]: f'https://{HOST}{object_path}?{QUERY_LABEL}'}
    for product, size in ARCHIVE_SIZES.items():
        assert receipt_index[product, 'headers']['status'] == 403
        ranged = receipt_index[product, 'range_headers']
        assert ranged['status'] == 206 and ranged['headers']['Content-Range'] == f'bytes 0-0/{size}'
        assert ranged['headers']['Content-Length'] == '1'
        assert ranged['headers']['Content-Type'] == 'application/zip'
    assert ('arrest', 'archive') not in receipt_index
    incident = receipt_index['incident', 'archive']
    assert incident['status'] == 200 and incident['saved_bytes'] == ARCHIVE_SIZES['incident']


def read_rows(archive, filename, expected_fields=None):
    """Read the CSV as text in memory and check field counts without recoding."""
    with archive.open(filename) as raw:
        reader = csv.DictReader(io.TextIOWrapper(raw, encoding='utf-8-sig', newline=''))
        if expected_fields is not None:
            assert reader.fieldnames == expected_fields
        rows = list(reader)
        assert all(None not in row and None not in row.values() for row in rows)
        return rows


def unique_index(rows, name):
    """Index a published key and assert uniqueness for this test only."""
    index = {row[name]: row for row in rows}
    assert len(index) == len(rows)
    return index


def check_drugs(archive):
    """Check original quantities, lookup codes, and paths from drug to agency."""
    drugs = read_rows(archive, 'NIBRS_SUSPECTED_DRUG.csv', EXPECTED_DRUG_FIELDS)
    drug_types = unique_index(read_rows(archive, 'NIBRS_SUSPECTED_DRUG_TYPE.csv'), 'suspected_drug_type_id')
    units = unique_index(read_rows(archive, 'NIBRS_DRUG_MEASURE_TYPE.csv'), 'drug_measure_type_id')
    properties = unique_index(read_rows(archive, 'NIBRS_PROPERTY.csv'), 'property_id')
    incidents = unique_index(read_rows(archive, 'NIBRS_incident.csv'), 'incident_id')
    agencies = unique_index(read_rows(archive, 'agencies.csv'), 'agency_id')
    assert all(row['state_abbr'] == 'VT' and row['data_year'] == '2024' for row in agencies.values())
    assert all(row['data_year'] == '2024' for row in incidents.values())
    assert all(row['data_year'] == '2024' for row in drugs)
    assert len(unique_index(drugs, 'nibrs_suspected_drug_id')) == len(drugs)
    quantity_missing = 0
    per_type = {}
    per_unit = {}
    date_years = set()
    for drug in drugs:
        property_row = properties[drug['property_id']]
        incident = incidents[property_row['incident_id']]
        agency = agencies[incident['agency_id']]
        assert agency['ori'] and property_row['data_year'] == '2024'
        date_years.add(incident['incident_date'][:4])
        drug_type = drug_types[drug['suspected_drug_type_id']]['suspected_drug_code']
        unit = units[drug['drug_measure_type_id']]['drug_measure_code']
        per_type[drug_type] = per_type.get(drug_type, 0) + 1
        per_unit[unit] = per_unit.get(unit, 0) + 1
        quantity = drug['est_drug_qty']
        if not quantity:
            quantity_missing += 1
        else:
            assert re.fullmatch(r'[0-9]+\.[0-9]{3}', quantity)
    assert any(row['est_drug_qty'] == '2.899' and row['suspected_drug_type_id'] == '2'
               and row['drug_measure_type_id'] == '1' for row in drugs)
    assert drug_types['2']['suspected_drug_name'] == 'Cocaine' and units['1']['drug_measure_code'] == 'GM'
    print('Drug rows, property rows, incident rows, agency rows:', len(drugs), len(properties), len(incidents), len(agencies))
    print('Drug type frequencies:', dict(sorted(per_type.items())))
    print('Unit code frequencies:', dict(sorted(per_unit.items())))
    print('Empty quantity fields:', quantity_missing)
    print('Incident date years linked to the drug table:', sorted(date_years))
    print('Quantities for Not Reported units:', sorted({row['est_drug_qty'] for row in drugs
          if units[row['drug_measure_type_id']]['drug_measure_code'] == 'XX'}))


def main():
    """Run the receipt, ZIP and data checks without writing outputs."""
    verify_robots()
    check_receipts()
    with zipfile.ZipFile(INCIDENT_ZIP) as archive:
        members = archive.infolist()
        assert len(members) == 48 and sum(member.file_size for member in members) == 9_901_367
        assert archive.testzip() is None
        for member in members:
            body = archive.read(member)
            assert not CREDENTIAL_PATTERN.search(body) and not EXTRA_CREDENTIAL_PATTERN.search(body)
        check_drugs(archive)
    for path in ROOT.iterdir():
        if path.is_file() and path.suffix not in ('.py', '.zip'):
            body = path.read_bytes()
            assert not CREDENTIAL_PATTERN.search(body) and not EXTRA_CREDENTIAL_PATTERN.search(body)
    print('PASS: prior robots provenance, seven receipts, three saved response hashes and sizes, ZIP CRCs, source field and join checks, credential-pattern scan.')


if __name__ == '__main__':
    main()
