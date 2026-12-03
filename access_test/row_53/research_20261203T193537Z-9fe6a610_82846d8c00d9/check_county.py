"""Verify Q-029 evidence integrity, schema, geography, and missing markers offline."""

from collections import Counter
import csv
from datetime import datetime, timedelta
from hashlib import sha256
import io
import json
import re
from urllib.parse import urlsplit

from probe_county import ADVERTISED_BYTES, DOCUMENT_EVIDENCE, EVIDENCE, FILENAME, HERE
from probe_county import LICENSE_FILENAME, ORIGINAL, PUBLIC_ADDRESS, STORAGE_PATH
from probe_county import check_prerequisites, signed_probe

FIELDS = (
    'county', 'county_name', 'num_below_p50', 'pop2018', 'ec_county', 'ec_se_county',
    'child_ec_county', 'child_ec_se_county', 'ec_grp_mem_county', 'ec_high_county',
    'ec_high_se_county', 'child_high_ec_county', 'child_high_ec_se_county',
    'ec_grp_mem_high_county', 'exposure_grp_mem_county', 'exposure_grp_mem_high_county',
    'child_exposure_county', 'child_high_exposure_county', 'bias_grp_mem_county',
    'bias_grp_mem_high_county', 'child_bias_county', 'child_high_bias_county',
    'clustering_county', 'support_ratio_county', 'volunteering_rate_county',
    'civic_organizations_county',
)
BLANKS = (2, 106, 71, 71, 360, 360, 77, 71, 71, 360, 360, 77, 77, 77,
          360, 360, 77, 77, 360, 360, 0, 0, 0, 0)
STATE_PREFIXES = (
    '01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 '
    '30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56'
).split()
STATE_COUNTS = (67, 28, 15, 75, 58, 62, 8, 3, 1, 67, 159, 4, 43, 102, 92, 99,
                105, 120, 64, 16, 24, 14, 83, 87, 81, 115, 52, 83, 16, 10, 21, 32,
                62, 100, 51, 88, 77, 36, 67, 5, 46, 66, 95, 245, 29, 14, 113, 39,
                55, 72, 23)
ROW_COUNT = 3089
COUNTY_WIDTHS = {4: 313, 5: 2776}
AUTAUGA_VALUES = {'ec_county': '.72077', 'clustering_county': '.10347',
                   'volunteering_rate_county': '.04355'}
CODE = re.compile(r'[0-9]{4,5}')
NUMBER = re.compile(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?')
QUERY_PATTERN = re.compile(rb'(?:[?&]|&amp;)X-Amz-[A-Za-z-]+=')


def check_evidence():
    """Check robots, request scope, one signed hop, the original payload, and notices."""
    original_license = check_prerequisites()
    assert (EVIDENCE / LICENSE_FILENAME).read_bytes() == original_license
    citations = (HERE / 'citations.md').read_text().split('```text\n')[1]
    assert citations == (ORIGINAL / 'citations.md').read_text().split('```text\n')[1]
    assert '10.1038/s41586-022-04996-4' in citations and '10.1038/s41586-022-04997-3' in citations

    assert {path.stem for path in EVIDENCE.glob('*.json')} == {'county-public', 'county-destination'}
    broker = json.loads((EVIDENCE / 'county-public.json').read_text())
    storage, data = read_payload()
    robot = json.loads((DOCUMENT_EVIDENCE / 'storage-robots.json').read_text())
    robot_time = datetime.fromisoformat(robot['retrieved_utc'])
    broker_time = datetime.fromisoformat(broker['retrieved_utc'])
    storage_time = datetime.fromisoformat(storage['retrieved_utc'])
    assert all(stamp.utcoffset() == timedelta(0) for stamp in (robot_time, broker_time, storage_time))
    assert robot_time < broker_time < storage_time
    assert storage_time - broker_time >= timedelta(seconds=signed_probe.MINIMUM_INTERVAL)
    assert broker['address'] == storage['public_request'] == PUBLIC_ADDRESS
    assert not urlsplit(broker['address']).query
    assert broker['status'] == 302 and broker['media_type'] == 'text/html'
    assert len(bytes.fromhex(broker['sha256'])) == 32 and 0 < broker['bytes'] <= signed_probe.LIMIT
    assert 'body' not in broker
    for receipt in (broker, storage):
        assert receipt['method'] == 'GET' and 'error' not in receipt
        assert receipt['destination_host'] == signed_probe.STORAGE
        assert receipt['destination_path'] == STORAGE_PATH
        assert receipt['query'] == signed_probe.WITHHELD
    return data


def read_payload():
    """Verify the retained CSV by receipt, SHA-256, exact byte size, and size cap."""
    receipt = json.loads((EVIDENCE / 'county-destination.json').read_text())
    assert receipt['status'] == 200 and receipt['media_type'] == 'text/csv'
    assert receipt['body'] == FILENAME
    data = (EVIDENCE / FILENAME).read_bytes()
    assert len(data) == receipt['bytes'] == ADVERTISED_BYTES <= signed_probe.LIMIT
    assert sha256(data).hexdigest() == receipt['sha256']
    return receipt, data


def check_csv(data):
    """Check the original text fields without normalizing, filling or exporting observations."""
    reader = csv.DictReader(io.StringIO(data.decode('utf-8'), newline=''), strict=True)
    assert tuple(reader.fieldnames or ()) == FIELDS
    counties = {}
    widths = Counter()
    prefixes = Counter()
    label_sets = {}
    blanks = Counter()
    for row in reader:
        assert tuple(row) == FIELDS and None not in row.values()
        code = row['county']
        assert CODE.fullmatch(code)
        if code == "1001":
            for field, value in AUTAUGA_VALUES.items():
                assert row[field] == value
        assert code not in counties
        counties[code] = row['county_name']
        widths[len(code)] += 1
        # Read the state portion for validation only. Do not write a padded code.
        prefix = code[:2] if len(code) == 5 else '0' + code[0]
        county_name, separator, state = row['county_name'].rpartition(', ')
        assert county_name and separator and state
        label_sets.setdefault(prefix, set()).add(state)
        prefixes[prefix] += 1
        for field in FIELDS[2:]:
            if row[field] == '':
                blanks[field] += 1
            else:
                assert NUMBER.fullmatch(row[field])
    assert len(counties) == ROW_COUNT and dict(widths) == COUNTY_WIDTHS
    assert dict(prefixes) == dict(zip(STATE_PREFIXES, STATE_COUNTS))
    assert all(len(labels) == 1 for labels in label_sets.values())
    assert len(set().union(*label_sets.values())) == len(STATE_PREFIXES) == 51
    assert label_sets['11'] == {'District of Columbia'}
    assert tuple(blanks[field] for field in FIELDS[2:]) == BLANKS
    assert counties['1001'] == 'Autauga, Alabama'
    assert counties['2261'] == 'Valdez-Cordova, Alaska'
    assert '2063' not in counties and '2066' not in counties
    assert sum(1 for code in counties if code.startswith('9') and len(code) == 4) == 8
    return sum(blanks.values())


def scan_public_files():
    """Look for incidental credentials and signed query patterns in publishable artifacts."""
    paths = [path for path in HERE.rglob('*') if path.is_file()]
    for path in paths:
        data = path.read_bytes()
        assert not signed_probe.CREDENTIAL.search(data), f'Credential pattern in {path.name}'
        assert not QUERY_PATTERN.search(data), f'Signed query pattern in {path.name}'
    return len(paths)


def main():
    """Run offline checks. Do not repeat the successful data request."""
    data = check_evidence()
    print('PASS: prerequisite robots and documentation hashes, two sanitized receipts, one hop, '
          'UTC order, county CSV hash and 10 MB limit, unchanged license, and both citations.')
    blanks = check_csv(data)
    print(f'PASS: {ROW_COUNT} unique county identifiers, {len(FIELDS)} columns, '
          f'{len(STATE_PREFIXES)} jurisdictions, string identifier widths, and {blanks} blank cells.')
    print(f'PASS: credential and signed-query pattern scan of {scan_public_files()} public files.')


if __name__ == '__main__':
    main()
