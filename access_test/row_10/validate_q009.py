"""Validate the two original CDC provisional county overdose count API test responses offline."""

import calendar
import json
from datetime import datetime
from hashlib import sha256

from access_test.row_10.probe import (
    AGENT, APPROVED_QUERY, BODY_SUFFIX, COUNTY_PROFILE, EVIDENCE, METADATA_SUFFIX,
    REPLIES, RESOURCES, ROOT, check_q009, reviewed_body,
)

COUNTY_TEST = 'q009-county-period'
INVENTORY_TEST = 'q009-period-inventory'
ENDING_DATE = 'monthendingdate'
ABSENT_KEYS = {'footnote', 'historicaldatacompletenessnote'}
TEST_VALUES = {
    'st_abbrev': 'AK', 'countyname': 'Wrangell', 'state_name': 'Alaska',
    'fips': '2275', 'statefips': '2', 'countyfips': '275', 'code2013': '6',
    'year': '2025', 'month': '12', ENDING_DATE: '2025-12-31T00:00:00.000',
    'provisional_drug_overdose': '0', 'percentage_of_records_pending': '0',
    'data_as_of': '2026-10-04T00:00:00.000', 'start_date': '2020-01-31T00:00:00.000',
    'end_date': '2026-03-31T00:00:00.000',
}
FIRST_MONTH = (2020, 1)
LAST_MONTH = (2026, 3)
SCOPE_YEARS = range(2017, 2026)
EXPECTED_MONTHS = 75
EXPECTED_ROWS_PER_MONTH = 3144
EXPECTED_SCOPE_MONTHS = 72
EXPECTED_SCOPE_ROWS = 226368


def read_api_test(identifier):
    """Verify the saved reply against the recorded request before parsing it."""
    log = json.loads((ROOT / REPLIES / (identifier + METADATA_SUFFIX)).read_bytes())
    path = ROOT / EVIDENCE / (identifier + BODY_SUFFIX)
    body = path.read_bytes()
    assert log == json.loads(path.with_suffix(BODY_SUFFIX + METADATA_SUFFIX).read_bytes())
    assert log['kind'] == APPROVED_QUERY and log['user_agent'] == AGENT
    assert log['address'] == RESOURCES[identifier][1] and log['method'] == 'GET'
    assert log['status'] == 200 and log['content_type'].split(';')[0] == 'application/json'
    assert log['body_saved'] and sha256(body).hexdigest() == log['sha256']
    assert len(body) == log['bytes']
    return json.loads(body)


def check_inventory(inventory, profile):
    """Compare every returned month end with the calendar, then reconcile the row totals."""
    expected_months = []
    for year in range(FIRST_MONTH[0], LAST_MONTH[0] + 1):
        for month in range(1, 13):
            if FIRST_MONTH <= (year, month) <= LAST_MONTH:
                last_day = calendar.monthrange(year, month)[1]
                expected_months.append(datetime(year, month, last_day).isoformat(timespec='milliseconds'))
    assert [entry[ENDING_DATE] for entry in inventory] == expected_months
    assert len(inventory) == EXPECTED_MONTHS
    all_rows = 0
    scope_rows = 0
    scope_months = 0
    for entry in inventory:
        # count(*) counts published source records. It does not count or sum deaths.
        assert set(entry) == {ENDING_DATE, 'source_rows'}
        row_count = int(entry['source_rows'])
        assert row_count == EXPECTED_ROWS_PER_MONTH
        all_rows += row_count
        if datetime.fromisoformat(entry[ENDING_DATE]).year in SCOPE_YEARS:
            scope_months += 1
            scope_rows += row_count
    assert scope_rows == EXPECTED_SCOPE_ROWS and scope_months == EXPECTED_SCOPE_MONTHS
    ending_date_profile = profile[ENDING_DATE]['cachedContents']
    assert expected_months[0] == ending_date_profile['smallest']
    assert expected_months[-1] == ending_date_profile['largest']
    assert all_rows == int(ending_date_profile['non_null']) and ending_date_profile['null'] == '0'
    print(f'{len(inventory)} consecutive month ends; {all_rows:,} source records. '
          f'{scope_months} in-scope month ends; {scope_rows:,} in-scope records.')


def main():
    """Check the policy, county observation, two omitted optional keys and date inventory."""
    check_q009(ROOT)
    metadata = json.loads(reviewed_body(ROOT, COUNTY_PROFILE))
    fields = {column['fieldName']: column for column in metadata['columns']}
    county_rows = read_api_test(COUNTY_TEST)
    assert len(county_rows) == 1 and county_rows[0] == TEST_VALUES
    assert set(fields) - county_rows[0].keys() == ABSENT_KEYS
    print('One county observation. All 15 returned fields match; two optional notes absent.')
    check_inventory(read_api_test(INVENTORY_TEST), fields)


if __name__ == '__main__':
    main()
