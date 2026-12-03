"""Verify the dated CMS distribution, county-year response and two coverage queries offline."""

import json
from urllib.parse import urlsplit

from access_test.row_10.probe import reviewed_body
from access_test.row_16.probe import BULK_HEADERS, RESOURCES, ROOT, SERIES_TITLE, check_terms

DATA_YEAR = '2024'
COUNTY_CODE = '01001'
FIRST_YEAR = 2013
LAST_YEAR = 2024
BULK_BYTES = 34_083_649
LICENSE_CATALOG = 'legacy-catalog'
TEST = 'county-test'
COVERAGE = 'county-years'
STATE_INVENTORY = 'state-coverage'
STATE_CODES = ('01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 '
               '29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56')
TERRITORIES = {'60': 'American Samoa', '66': 'Guam', '69': 'Northern Mariana Islands',
               '72': 'Puerto Rico', '78': 'Virgin Islands'}


def saved_json(resource):
    """Parse the hash-verified source body, not the text of the report."""
    return json.loads(reviewed_body(ROOT, resource, RESOURCES))


def check_distribution():
    """Match the release-specific API and the CSV to the publisher's metadata."""
    catalog = saved_json(LICENSE_CATALOG)
    entries = [entry for entry in catalog['dataset'] if entry['title'] == SERIES_TITLE]
    assert len(entries) == 1
    distributions = entries[0]['distribution']
    assert len(distributions) == 3 and entries[0]['accrualPeriodicity'] == 'R/P1Y'
    assert all(item['temporal'] == '2024-01-01/2024-12-31' for item in distributions)
    assert all(item['modified'] == '2026-06-11' for item in distributions)
    bulk = [item for item in distributions if item['format'] == 'CSV']
    assert len(bulk) == 1 and bulk[0]['downloadURL'] == RESOURCES[BULK_HEADERS][1]
    assert bulk[0]['resourcesAPI'] == RESOURCES['resources'][1]
    assert bulk[0]['describedBy'] == RESOURCES['fields'][1]
    file_sizes = {item['downloadURL']: item['fileSize'] for item in saved_json('resources')['data']}
    assert file_sizes[bulk[0]['downloadURL']] == BULK_BYTES
    assert file_sizes[RESOURCES['methodology'][1]] == len(reviewed_body(ROOT, 'methodology', RESOURCES))
    api_addresses = {item['accessURL'] for item in distributions if item['format'] == 'API'}
    assert len(api_addresses) == 2
    for name in (TEST, COVERAGE, STATE_INVENTORY):
        target = urlsplit(RESOURCES[name][1])._replace(query='').geturl()
        assert target in api_addresses and target.rsplit('/', 1)[0] == bulk[0]['describedBy'].rsplit('/', 1)[0]
    metadata = json.loads((ROOT / 'requests' / (BULK_HEADERS + '.json')).read_bytes())
    assert metadata['status'] == 200 and metadata['bytes'] == 0 and not metadata['body_saved']
    assert metadata['content_length'] is None and metadata['content_type'] == 'text/csv'


def check_sample():
    """Check all field names and compare the two published rates at their displayed precision."""
    sample = saved_json(TEST)
    assert len(sample) == 1
    record = sample[0]
    expected = [field['name'] for field in saved_json('fields')['data']['fields']]
    assert len(expected) == 18 and set(record) == set(expected)
    assert (record['Year'], record['Prscrbr_Geo_Lvl'], record['Prscrbr_Geo_Cd']) == (DATA_YEAR, 'County', COUNTY_CODE)
    assert (record['Prscrbr_Geo_Desc'], record['Breakout_Type'], record['Breakout']) == ('Alabama:Autauga', 'Totals', 'Overall')
    assert (record['Tot_Opioid_Clms'], record['Tot_Clms'], record['LA_Tot_Opioid_Clms']) == ('23010', '238995', '2011')
    assert record['RUCA_Cd'] == '' and all(isinstance(value, str) for value in record.values())
    opioid_share = 100 * int(record['Tot_Opioid_Clms']) / int(record['Tot_Clms'])
    long_acting_share = 100 * int(record['LA_Tot_Opioid_Clms']) / int(record['Tot_Opioid_Clms'])
    assert f'{opioid_share:.2f}' == record['Opioid_Prscrbng_Rate'] == '9.63'
    assert f'{long_acting_share:.2f}' == record['LA_Opioid_Prscrbng_Rate'] == '8.74'


def check_coverage():
    """Use only projected years and jurisdiction names; never infer full county coverage."""
    periods = saved_json(COVERAGE)
    assert all(set(row) == {'Year'} for row in periods)
    assert sorted(int(row['Year']) for row in periods) == list(range(FIRST_YEAR, LAST_YEAR + 1))
    states = saved_json(STATE_INVENTORY)
    assert len(states) == 56 and all(set(row) == {'Prscrbr_Geo_Cd', 'Prscrbr_Geo_Desc'} for row in states)
    names = {row['Prscrbr_Geo_Cd']: row['Prscrbr_Geo_Desc'] for row in states}
    assert set(names) == set(STATE_CODES.split()) | set(TERRITORIES)
    assert names['11'] == 'District of Columbia' and all(names[code] == name for code, name in TERRITORIES.items())


def main():
    """Verify permissions, route identity, the numerical sample and the two coverage responses."""
    check_terms(ROOT)
    check_distribution()
    check_sample()
    check_coverage()
    print('Verified the CMS license, bulk size, 18 county fields, 12 annual labels and 56 state-level jurisdictions.')


if __name__ == '__main__':
    main()
