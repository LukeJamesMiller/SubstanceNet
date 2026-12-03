"""Verify the NCHS county-week test, coverage, suppression profile and size estimate offline."""

import csv
import json
from datetime import date, timedelta
from io import StringIO

from access_test.row_10.probe import reviewed_body
from access_test.row_13.probe import PROFILE, RESOURCES, ROOT, check_public_license

SAMPLE = 'weekly-sample'
PERIODS = 'week-inventory'
AREAS = 'area-inventory'
HISTORY = 'archived-updates'
COLUMNS = ('data_as_of', 'mmwr_week', 'week_ending_date', 'jurisdiction_of_occurrence', 'state', 'county',
           'stfips', 'cofips', 'fips_code', 'urban_rural_code', 'covid_19_deaths', 'total_deaths', 'footnote')
SAMPLE_VALUES = ('2023-04-05T00:00:00.000', '1', '2021-01-09T00:00:00.000', 'United States', 'CA',
                 'Los Angeles County', '6', '37', '6037', 'Large central metro', '1998', '3835', '')
STATE_CODES = set(('AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT '
                   'NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT VA VT WA WI WV WY').split())
FIRST = date(2020, 1, 4)
LAST = date(2023, 4, 1)
WEEKS = 170
COUNTIES = 3142
TOTAL = 534140
COVID_NULLS = 145641
ALL_CAUSE_NULLS = 292540
NOTED = 389657
FOOTNOTE = ('One or more data cells have counts between 1-9 and have been suppressed in accordance '
            'with NCHS confidentiality standards.')
HISTORY_COUNT = 30


def read_json(identifier):
    """Load a verified reply with the address and hash of the original request."""
    return json.loads(reviewed_body(ROOT, identifier, RESOURCES))


def sample_widths():
    """Compare the complete CSV with the expected source cells, including the unpadded codes."""
    body = reviewed_body(ROOT, SAMPLE, RESOURCES)
    parsed = csv.reader(StringIO(body.decode('utf-8'), newline=''))
    assert [tuple(row) for row in parsed] == [COLUMNS, SAMPLE_VALUES]
    lines = body.splitlines(keepends=True)
    assert len(lines) == 2
    print(f'One county-week, {len(COLUMNS)} columns, {len(body)} CSV bytes.')
    return len(lines[0]), len(lines[1])


def check_coverage():
    """Verify successive Saturdays and the independent counts of state and county codes."""
    groups = read_json(PERIODS)
    assert len(groups) == WEEKS
    for offset, group in enumerate(groups):
        expected = FIRST + timedelta(weeks=offset)
        assert group['week_ending_date'] == expected.isoformat() + 'T00:00:00.000'
        assert int(group['records']) == int(group['county_codes']) == COUNTIES
    assert expected == LAST and WEEKS * COUNTIES == TOTAL
    areas = read_json(AREAS)
    assert len(areas) == len(STATE_CODES) and {group['state'] for group in areas} == STATE_CODES
    for group in areas:
        assert int(group['county_codes']) * WEEKS == int(group['records'])
    assert sum(int(group['county_codes']) for group in areas) == COUNTIES
    assert sum(int(group['records']) for group in areas) == TOTAL
    assert sum(int(group['reported_cells']) for group in areas) == TOTAL - COVID_NULLS
    print(f'{WEEKS} week ends, {len(areas)} jurisdictions, {COUNTIES:,} county codes, {TOTAL:,} records.')


def check_profile(widths):
    """Verify the published suppression marker and compute a sample-based CSV size estimate."""
    columns = read_json(PROFILE)['columns']
    assert tuple(column['fieldName'] for column in columns) == COLUMNS
    distributions = {column['fieldName']: column['cachedContents'] for column in columns}
    assert all(int(distribution['count']) == TOTAL for distribution in distributions.values())
    assert int(distributions['covid_19_deaths']['null']) == COVID_NULLS
    assert int(distributions['total_deaths']['null']) == ALL_CAUSE_NULLS
    assert distributions['footnote']['top'] == [{'item': FOOTNOTE, 'count': str(NOTED)}]
    assert int(distributions['footnote']['non_null']) == NOTED
    header, sample_row = widths
    # Allow for the note and its CSV quotes on noted records; other widths come from one sample.
    approx_bytes = header + TOTAL * sample_row + NOTED * (len(FOOTNOTE.encode()) + 2)
    print(f'{COVID_NULLS:,} blank COVID-19 counts. {NOTED:,} nonblank footnotes. '
          f'{approx_bytes:,} estimated CSV bytes ({header} + {TOTAL} × {sample_row} plus quoted notes).')


def check_history():
    """Distinguish catalog update entries from numerical releases without reading archive bodies."""
    records = read_json(HISTORY)
    assert len(records) == HISTORY_COUNT and all('rows' not in record for record in records)
    assert all('url' in record['archive_link'] for record in records)
    stamps = [record['update_date'] for record in records]
    assert len(set(stamps)) == len(records) and stamps == sorted(stamps)
    print(f'{len(stamps)} HHS catalog entries, {stamps[0][:10]} to {stamps[-1][:10]}. No row totals.')


def main():
    """Run the offline source checks without replacing missing cells or changing geographic codes."""
    check_public_license(ROOT)
    widths = sample_widths()
    check_coverage()
    check_profile(widths)
    check_history()


if __name__ == '__main__':
    main()
