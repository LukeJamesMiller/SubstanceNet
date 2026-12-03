"""Verify the two CDC test exports, coverage inventories and size estimates offline."""

import calendar
import csv
import json
from datetime import date
from io import StringIO

from access_test.row_10.probe import reviewed_body
from access_test.row_12.probe import RESOURCES, ROOT, check_public_license

STATE_PROFILE = 'xkb8-kh2a'
REGION_PROFILE = '8hzs-zshh'
STATE_COLUMNS = ('state', 'year', 'month', 'period', 'indicator', 'data_value', 'percent_complete',
                 'percent_pending_investigation', 'state_name', 'footnote', 'footnote_symbol', 'predicted_value')
REGION_COLUMNS = ('data_as_of', 'death_year', 'death_month', 'jurisdiction_occurrence', 'drug_involved',
                  'time_period', 'month_ending_date', 'drug_overdose_deaths', 'footnote')
STATE_VALUES = [
    ('CA', '2025', 'December', '12 month-ending', 'Opioids (T40.0-T40.4,T40.6)', '5349',
     '100', '0.14892162', 'California', '', '', '5383'),
    ('CA', '2025', 'December', '12 month-ending', 'Percent with drugs specified', '96.73997127',
     '100', '0.14892162', 'California', '', '', ''),
]
REGION_VALUES = [
    ('2026-07-05T00:00:00.000', '2025', 'December', 'Region 9', 'Fentanyl', '12 month-ending',
     '2025-12-31T00:00:00.000', '6948', ''),
]
STATE_CODES = set(('AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA MA MD ME MI MN MO MS MT '
                   'NC ND NE NH NJ NM NV NY OH OK OR PA PR RI SC SD TN TX US UT VA VT WA WI WV WY YC').split())
STATE_FIRST = date(2015, 1, 31)
STATE_LAST = date(2026, 6, 30)
REGION_FIRST = date(2019, 1, 31)
REGION_LAST = date(2025, 12, 31)
SCOPE_FIRST = date(2017, 1, 31)
SCOPE_LAST = date(2025, 12, 31)
STATE_PER_PERIOD = 639
REGION_PER_PERIOD = 132
STATE_TOTAL = 88182
REGION_TOTAL = 11088
STATE_IN_SCOPE = 69012
STATE_AREAS = 'state-areas'
STATE_PERIODS = 'state-periods'
REGION_PERIODS = 'region-periods'
LA_SERIES = 'la-indicators'
LA_LABELS = {'Number of Deaths', 'Number of Drug Overdose Deaths', 'Percent with drugs specified'}
STATE_SAMPLE = 'state-test'
REGION_SAMPLE = 'region-test'


def read_json(identifier):
    """Read a hash-verified JSON reply from the row 12 evidence directory."""
    return json.loads(reviewed_body(ROOT, identifier, RESOURCES))


def check_sample(identifier, columns, observations):
    """Compare the entire CSV and return the original header and observation lengths in bytes."""
    body = reviewed_body(ROOT, identifier, RESOURCES)
    parsed = list(csv.reader(StringIO(body.decode('utf-8'), newline='')))
    expected = [columns, *observations]
    assert [tuple(fields) for fields in parsed] == expected, identifier
    lines = body.splitlines(keepends=True)
    widths = [len(line) for line in lines[1:]]
    print(f'{identifier}: {len(widths)} observation(s), {len(columns)} columns, {len(body)} original bytes.')
    return len(lines[0]), sum(widths) / len(widths)


def check_periods(identifier, first, last, per_period, in_scope):
    """Compare the returned groups with every calendar month end in the named interval."""
    expected_dates = set()
    for year in range(first.year, last.year + 1):
        for month in range(1, 13):
            month_end = date(year, month, calendar.monthrange(year, month)[1])
            if first <= month_end <= last:
                expected_dates.add(month_end)
    actual_dates = set()
    for group in read_json(identifier):
        if identifier == STATE_PERIODS:
            year = int(group['year'])
            month = list(calendar.month_name).index(group['month'])
            ending = date(year, month, calendar.monthrange(year, month)[1])
        else:
            ending = date.fromisoformat(group['month_ending_date'].split('T')[0])
        assert ending not in actual_dates and int(group['source_rows']) == per_period
        actual_dates.add(ending)
    assert actual_dates == expected_dates
    scope_dates = [ending for ending in actual_dates if SCOPE_FIRST <= ending <= SCOPE_LAST]
    assert in_scope == per_period * len(scope_dates)
    print(f'{identifier}: {len(actual_dates)} month ends; {len(scope_dates)} in scope ({in_scope:,} records).')


def check_areas():
    """Verify jurisdiction codes and identify the indicators present for Louisiana."""
    areas = read_json(STATE_AREAS)
    assert len(areas) == len(STATE_CODES) and {item['state'] for item in areas} == STATE_CODES
    assert sum(int(item['source_rows']) for item in areas) == STATE_TOTAL
    for item in areas:
        assert item['source_rows'] == ('414' if item['state'] == 'LA' else '1656')
    indicators = read_json(LA_SERIES)
    assert len(indicators) == len(LA_LABELS) and {item['indicator'] for item in indicators} == LA_LABELS
    assert all(item['source_rows'] == '138' for item in indicators)
    print('54 state-table area codes. Three Louisiana indicators and no drug-class indicator.')


def estimate_bytes(identifier, shape, note_fields, all_rows, scope_rows):
    """Add publisher-profiled nonblank note lengths to the sampled CSV row width."""
    profile = read_json(identifier)
    columns = {field['fieldName']: field['cachedContents'] for field in profile['columns']}
    assert list(columns) == list(STATE_COLUMNS if identifier == STATE_PROFILE else REGION_COLUMNS)
    additional = 0
    for field in note_fields:
        distribution = columns[field]
        assert int(distribution['count']) == all_rows
        assert sum(int(item['count']) for item in distribution['top']) == int(distribution['non_null'])
        for item in distribution['top']:
            # The CSV surrounds nonempty notes with two quotes. None of the notes contains a quote.
            assert '"' not in item['item']
            additional += (2 + len(item['item'].encode('utf-8'))) * int(item['count'])
    header, sample_width = shape
    mean_width = sample_width + additional / all_rows
    print(f'{identifier}: estimated CSV bytes {round(header + scope_rows * mean_width):,} in scope; '
          f'{round(header + all_rows * mean_width):,} whole.')


def main():
    """Check publication authority, reported values, period counts and size arithmetic."""
    check_public_license(ROOT)
    state_shape = check_sample(STATE_SAMPLE, STATE_COLUMNS, STATE_VALUES)
    region_shape = check_sample(REGION_SAMPLE, REGION_COLUMNS, REGION_VALUES)
    check_periods(STATE_PERIODS, STATE_FIRST, STATE_LAST, STATE_PER_PERIOD, STATE_IN_SCOPE)
    check_periods(REGION_PERIODS, REGION_FIRST, REGION_LAST, REGION_PER_PERIOD, REGION_TOTAL)
    check_areas()
    estimate_bytes(STATE_PROFILE, state_shape, ('footnote', 'footnote_symbol'), STATE_TOTAL, STATE_IN_SCOPE)
    estimate_bytes(REGION_PROFILE, region_shape, ('footnote',), REGION_TOTAL, REGION_TOTAL)


if __name__ == '__main__':
    main()
