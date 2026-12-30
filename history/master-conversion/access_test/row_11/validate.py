"""Validate the original county observation and the NCHS coverage evidence offline."""

import csv
import json
from io import StringIO

from access_test.row_10.probe import reviewed_body
from access_test.row_11.probe import RESOURCES, ROOT, check_public_license

CURRENT_PROFILE = 'rpvx-m2md'
COUNTY_REPLY = 'test-county-year'
STATE_REPLY = 'state-inventory'
EXPECTED_FIELDS = (
    'fips', 'year', 'state', 'fipsstate', 'county', 'population', 'model_based_death_rate',
    'standard_deviation', 'lower95ci', 'upper95ci', 'urbanrural', 'censusdivision',
)
EXPECTED_VALUES = (
    '1001', '2021', 'Alabama', '1', 'Autauga County, AL', '59095', '16.51831348',
    '1.68888088', '13.53920264', '20.15406563', 'Medium Metro', '6',
)
FIRST_YEAR = 2003
LAST_YEAR = 2021
SCOPE_YEARS = range(2017, 2026)
ROWS_PER_YEAR = 3136
TOTAL_ROWS = 59584
IN_PERIOD = 15680
STATES = set(('Alabama;Alaska;Arizona;Arkansas;California;Colorado;Connecticut;Delaware;'
              'District of Columbia;Florida;Georgia;Hawaii;Idaho;Illinois;Indiana;Iowa;Kansas;'
              'Kentucky;Louisiana;Maine;Maryland;Massachusetts;Michigan;Minnesota;Mississippi;'
              'Missouri;Montana;Nebraska;Nevada;New Hampshire;New Jersey;New Mexico;New York;'
              'North Carolina;North Dakota;Ohio;Oklahoma;Oregon;Pennsylvania;Rhode Island;'
              'South Carolina;South Dakota;Tennessee;Texas;Utah;Vermont;Virginia;Washington;'
              'West Virginia;Wisconsin;Wyoming').split(';'))


def validate_observation():
    """Compare the sample in published column order without numeric conversion."""
    original = reviewed_body(ROOT, COUNTY_REPLY, RESOURCES)
    parsed = list(csv.reader(StringIO(original.decode('utf-8'), newline='')))
    assert parsed == [list(EXPECTED_FIELDS), list(EXPECTED_VALUES)]
    print('One county and year. All 12 fields match, including the published FIPS string and limits.')
    return original


def validate_coverage():
    """Reconcile the state's source-row counts with the publisher's annual profile."""
    profile = json.loads(reviewed_body(ROOT, CURRENT_PROFILE, RESOURCES))
    fields = {column['fieldName']: column['cachedContents'] for column in profile['columns']}
    assert list(fields) == list(EXPECTED_FIELDS)
    for field in fields.values():
        assert int(field['non_null']) == TOTAL_ROWS and int(field['null']) == 0
    assert int(fields['fips']['cardinality']) == ROWS_PER_YEAR
    periods = fields['year']['top']
    expected_years = set(range(FIRST_YEAR, LAST_YEAR + 1))
    assert len(periods) == len(expected_years)
    assert {int(period['item']) for period in periods} == expected_years
    assert all(int(period['count']) == ROWS_PER_YEAR for period in periods)
    jurisdictions = json.loads(reviewed_body(ROOT, STATE_REPLY, RESOURCES))
    assert len(jurisdictions) == len(STATES)
    assert {group['state'] for group in jurisdictions} == STATES
    assert sum(int(group['source_rows']) for group in jurisdictions) == TOTAL_ROWS
    assert len(expected_years & set(SCOPE_YEARS)) * ROWS_PER_YEAR == IN_PERIOD
    print(f'{len(expected_years)} years, {ROWS_PER_YEAR:,} records per year. '
          f'{IN_PERIOD:,} records in scope. The 51 jurisdictions sum to {TOTAL_ROWS:,} records.')


def main():
    """Check the public license, response contents and sample-based sizing arithmetic."""
    check_public_license(ROOT)
    original = validate_observation()
    validate_coverage()
    header, observation = original.splitlines(keepends=True)
    for description, records in [('in-period rows', IN_PERIOD), ('whole current table', TOTAL_ROWS)]:
        estimate = len(header) + records * len(observation)
        print(f'{description}: {estimate:,} CSV bytes if every observation had the test row length.')


if __name__ == '__main__':
    main()
