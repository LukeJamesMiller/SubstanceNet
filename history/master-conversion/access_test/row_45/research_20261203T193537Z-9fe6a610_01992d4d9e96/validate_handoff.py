"""Verify the Q-028 owner handoff without making requests or writing source data."""

import base64
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[3]
HANDOFF_FILE = 'county_eviction_estimates_2000_2018.csv'
HANDOFF_COMMIT = '7a23d24f6a19e753a0572289dc42d1595711d675'
HANDOFF_SHA256 = 'c8c1c4c30395799079bb85741714fc5543cf68c4ce460abf6339a22461312971'
HANDOFF_SIZE = 4_193_454
MAXIMUM_TEST_BYTES = 10_000_000
CAPTURE_FILE = 'manual/row_45/Eviction Lab Data Downloads.html'
CAPTURE_SHA256 = '559d9bebcdef8f5e1a67d44f38ce1d62c06c0066365acc240f542b884ef240b5'
INVENTORY_PATH = Path('access_test/row_45/research_20261203T193537Z-9fe6a610_d65ac702e8ea/capture-inventory.json')
ANNOUNCEMENT_PATH = Path('access_test/row_45/research_20261203T022819Z-35c5d659_c9ed6c0211b8/v2-release.body')
SOURCE_FOLDER = 'https://eviction-lab-data-downloads.s3.amazonaws.com/estimating-eviction-prevalance-across-us/'
DECLARATION = 'This data is shared under the terms of the Open Data Commons Attribution License (ODC-BY 1.0).'
LICENSE_URL = 'https://opendatacommons.org/licenses/by/1-0/'
FILING_FIELDS = ('filings_ci_95_lower', 'filings_estimate', 'filings_ci_95_upper')
HOUSEHOLD_FIELDS = ('hh_threat_95_lower', 'hh_threat_estimate', 'hh_threat_95_upper')
COUNT_FIELDS = ('renting_hh',) + FILING_FIELDS + HOUSEHOLD_FIELDS
FLAG_FIELDS = ('ind_filings_court_issued', 'ind_filings_court_issued_LT', 'ind_hht_observed')
COLUMNS = (
    'state', 'county', 'FIPS_state', 'FIPS_county', 'year', 'renting_hh',
    'filings_estimate', 'filings_ci_95_lower', 'filings_ci_95_upper',
    'ind_filings_court_issued', 'ind_filings_court_issued_LT', 'hh_threat_estimate',
    'hh_threat_95_lower', 'hh_threat_95_upper', 'ind_hht_observed',
)
EXPECTED_FLAGS = {
    ('0', '', '0'): 26470, ('1', '0', '0'): 15957, ('1', '0', '1'): 10382,
    ('1', '1', '0'): 5098, ('1', '1', '1'): 1810,
}
YEARS = tuple(str(year) for year in range(2000, 2019))
COLLECTION_YEARS = ('2017', '2018')
COUNTIES_PER_YEAR = 3_143
JURISDICTIONS = set('01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56'.split())
INTEGER_PATTERN = re.compile(r'[0-9]+')
STATE_PATTERN = re.compile(r'[0-9]{2}')
COUNTY_PATTERN = re.compile(r'[0-9]{5}')
MAPBOX_SECRET_PATTERN = re.compile(rb'\bsk\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')


def verify_provenance():
    """Check the owner upload and match it to the prior directory evidence."""
    data = (REPOSITORY / 'manual/row_45' / HANDOFF_FILE).read_bytes()
    blob_specification = f'{HANDOFF_COMMIT}:{HANDOFF_FILE}'
    committed = subprocess.check_output(['git', 'show', blob_specification], cwd=REPOSITORY)
    assert data == committed, 'Owner upload bytes differ from the pinned Git blob'
    assert len(data) == HANDOFF_SIZE < MAXIMUM_TEST_BYTES
    assert hashlib.sha256(data).hexdigest() == HANDOFF_SHA256
    assert data.isascii()
    assert data.count(b'\r\n') == data.count(b'\n') == data.count(b'\r')
    assert data.count(b'\r\n') == COUNTIES_PER_YEAR * len(YEARS) + 1
    assert data.endswith(b'\r\n')
    assert not MAPBOX_SECRET_PATTERN.search(data), 'Matching Mapbox secret-token pattern in CSV'

    capture = (REPOSITORY / CAPTURE_FILE).read_bytes()
    inventory = json.loads((REPOSITORY / INVENTORY_PATH).read_text(encoding='utf-8'))
    assert hashlib.sha256(capture).hexdigest() == inventory['sha256'] == CAPTURE_SHA256
    assert len(capture) == inventory['size_bytes']
    # The rendered license name is split by the anchor tag in the HTML.
    capture_without_anchors = re.sub(rb"</?a\b[^>]*>", b"", capture)
    assert inventory['license_notice'] == DECLARATION and DECLARATION.encode() in capture_without_anchors
    assert inventory['license_url'] == LICENSE_URL and LICENSE_URL.encode() in capture
    assert inventory['citation'].encode() in capture
    matching_objects = [entry for entry in inventory['objects'] if entry['name'] == HANDOFF_FILE]
    assert len(matching_objects) == 1
    assert matching_objects[0]['url'] == SOURCE_FOLDER + HANDOFF_FILE
    assert matching_objects[0]['url'].encode() in capture
    assert matching_objects[0]['size_as_displayed'] == '4 MB'
    assert inventory['retrieval_time'] is None

    announcement = json.loads((REPOSITORY / ANNOUNCEMENT_PATH).read_bytes())
    announcement_body = base64.b64decode(announcement['content']).decode('utf-8')
    assert 'unique households that receive at least one eviction filing a year' in announcement_body
    assert '95% credible intervals' in announcement_body
    return data


def verify_content(data):
    """Check the schema, county-year keys, flag literals and numerical fields."""
    stream = io.StringIO(data.decode('ascii'), newline='')
    reader = csv.DictReader(stream, strict=True)
    assert tuple(reader.fieldnames) == COLUMNS
    county_sets = defaultdict(set)
    state_names = defaultdict(set)
    county_names = defaultdict(set)
    flag_counts = Counter()
    in_scope_flags = defaultdict(Counter)
    zero_counts = Counter()
    for row in reader:
        assert None not in row and None not in row.values(), f'Wrong width at line {reader.line_num}'
        state = row['FIPS_state']
        county = row['FIPS_county']
        year = row['year']
        assert STATE_PATTERN.fullmatch(state) and COUNTY_PATTERN.fullmatch(county)
        assert county.startswith(state) and row['state'] and row['county']
        assert county not in county_sets[year], f'Duplicate county-year: {county}, {year}'
        county_sets[year].add(county)
        state_names[state].add(row['state'])
        county_names[county].add(row['county'])

        flags = tuple(row[field] for field in FLAG_FIELDS)
        flag_counts[flags] += 1
        if year in COLLECTION_YEARS:
            in_scope_flags[year][flags] += 1

        for field in COUNT_FIELDS:
            assert INTEGER_PATTERN.fullmatch(row[field]), f'Non-integer count at line {reader.line_num}'
            if row[field] == '0':
                zero_counts[field] += 1
        for fields in (FILING_FIELDS, HOUSEHOLD_FIELDS):
            lower, estimate, upper = (int(row[field]) for field in fields)
            assert lower <= estimate <= upper, f'Unordered estimate bounds at line {reader.line_num}'

    assert set(county_sets) == set(YEARS)
    reference_counties = county_sets[YEARS[0]]
    assert len(reference_counties) == COUNTIES_PER_YEAR
    assert all(counties == reference_counties for counties in county_sets.values())
    assert set(state_names) == JURISDICTIONS and state_names['11'] == {'District Of Columbia'}
    assert all(len(names) == 1 for names in state_names.values())
    assert all(len(names) == 1 for names in county_names.values())
    assert flag_counts == EXPECTED_FLAGS
    assert zero_counts['filings_estimate'] == 1722 and zero_counts['hh_threat_estimate'] == 1735

    print(f'PASS: {sum(flag_counts.values()):,} data rows; {len(COLUMNS)} columns; {COUNTIES_PER_YEAR:,} county codes per year, 2000–2018.')
    print(f'PASS: {len(JURISDICTIONS)} state-level codes (50 states and DC); no territory codes.')
    print('PASS: count fields and ordered bounds; flag pattern counts:', sorted(flag_counts.items()))
    print('Literal zeros in count fields:', dict(sorted(zero_counts.items())))
    for year in COLLECTION_YEARS:
        print(f'{year} flag pattern counts:', sorted(in_scope_flags[year].items()))


def main():
    """Run the local checks and print the measured handoff and coverage results."""
    data = verify_provenance()
    print(f'PASS: pinned owner upload, exact byte size {len(data):,}, and SHA-256 {HANDOFF_SHA256}.')
    print('PASS: captured inventory URL, notice, citation, and scope of the 2022 announcement.')
    verify_content(data)


if __name__ == '__main__':
    main()
