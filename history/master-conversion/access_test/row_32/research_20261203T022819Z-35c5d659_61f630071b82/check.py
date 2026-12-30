"""Validate the original retained CDC PLACES evidence without network requests."""
from collections import Counter
import hashlib
import json

from probe import BODY_LIMIT, EVIDENCE, REQUEST_LIMIT, SECRET

RELEASE_ROWS = {
    2020: ('dv4u-3x3q', {2017: 25144, 2018: 150864}),
    2021: ('pqpp-u99h', {2018: 50288, 2019: 137368}),
    2022: ('duw2-7jbt', {2019: 24968, 2020: 163488}),
    2023: ('h3ej-a9ec', {2020: 50304, 2021: 178466}),
    2024: ('fu4u-a9bh', {2021: 24624, 2022: 216262}),
    2025: ('swc5-untb', {2022: 31450, 2023: 197848}),
}
DOCUMENTATION_DENIALS = {'cdc-download-index', 'cdc-methods', 'cdc-faq', 'cdc-measures'}
MEASURES = {'BINGE', 'CSMOKING', 'DEPRESSION'}
TYPES = {'AgeAdjPrv', 'CrdPrv'}


def load(label):
    """Read an unchanged response for validation."""
    return json.loads((EVIDENCE / f'{label}.body').read_bytes())


def validate_requests():
    """Check provenance, body hashes and sizes for each request."""
    manifests = sorted(EVIDENCE.glob('*.request.json'))
    assert len(manifests) == REQUEST_LIMIT
    body_names = set()
    for manifest in manifests:
        record = json.loads(manifest.read_text())
        assert record['url'].startswith('https://') and record['retrieved_at_utc'].endswith('+00:00')
        label = manifest.name.removesuffix('.request.json')
        expected_status = 403 if label in DOCUMENTATION_DENIALS else 200
        assert record['status'] == expected_status
        if record['method'] == 'HEAD':
            assert 'body' not in record and record['headers']['Content-Length'] == '0'
            assert record['headers']['Content-Type'].startswith('text/csv')
            continue
        body = (EVIDENCE / record['body']).read_bytes()
        assert 0 < len(body) == record['bytes'] <= BODY_LIMIT
        assert hashlib.sha256(body).hexdigest() == record['sha256']
        assert not SECRET.search(body) and record['credential_pattern_matches'] == 0
        body_names.add(record['body'])
    assert body_names == {body.name for body in EVIDENCE.glob('*.body')}
    print(f'{len(manifests)} request manifests and {len(body_names)} original bodies verified')


def validate_releases():
    """Check every release's publisher, license, coverage and row counts."""
    total_rows = 0
    for release, (identifier, year_counts) in RELEASE_ROWS.items():
        profile = load(f'profile-{release}')
        assert profile['id'] == identifier and str(release) in profile['name']
        assert profile['license']['name'] == 'Public Domain'
        assert profile['attribution'].startswith('Centers for Disease Control and Prevention')
        columns = {column['fieldName']: column for column in profile['columns']}
        year_column = columns['year']['cachedContents']
        observed = {int(item['item']): int(item['count']) for item in year_column['top']}
        assert observed == year_counts and sum(observed.values()) == int(year_column['count'])
        total_rows += int(year_column['count'])
        if release == 2020:
            assert 'locationid' not in columns
        else:
            assert columns['locationid']['dataTypeName'] == 'text'
        if release == 2025:
            note_column = columns['data_value_footnote_symbol']['cachedContents']
            assert {entry['item']: int(entry['count']) for entry in note_column['top']} == {'*': 66, '#': 14}
            for field in ('data_value', 'low_confidence_limit', 'high_confidence_limit'):
                assert int(columns[field]['cachedContents']['non_null']) == 229232
    assert total_rows == 1_251_074
    print(f'{len(RELEASE_ROWS)} public-domain profiles; {total_rows:,} rows across vintages')


def validate_county_and_coverage():
    """Check bounded estimates and nonnumerical release inventories."""
    sample = load('county-period')
    keys = Counter((entry['measureid'], entry['datavaluetypeid']) for entry in sample)
    assert len(sample) == 6 and set(keys.values()) == {1}
    assert set(keys) == {(measure, estimate_type) for measure in MEASURES for estimate_type in TYPES}
    for entry in sample:
        assert entry['locationid'] == '01001' and entry['year'] == '2023'
        assert entry['locationname'] == 'Autauga' and entry['stateabbr'] == 'AL'
        assert entry['data_value_unit'] == '%' and entry['datasource'] == 'BRFSS'
        assert float(entry['low_confidence_limit']) <= float(entry['data_value']) <= float(entry['high_confidence_limit'])
    inventory = load('coverage-2025')
    counts_by_year = Counter()
    location_counts = Counter()
    states = {'2022': set(), '2023': set()}
    for entry in inventory:
        year = entry['year']
        state = entry['stateabbr']
        assert state not in states[year]
        states[year].add(state)
        counts_by_year[year] += int(entry['source_rows'])
        location_counts[year] += int(entry['location_ids'])
    assert counts_by_year == {'2022': 31450, '2023': 197848}
    assert location_counts == {'2022': 3145, '2023': 2958}
    assert len(states['2022']) == 52 and states['2022'] - states['2023'] == {'KY', 'PA'}
    assert states['2023'] <= states['2022']
    assert {'US', 'DC'} <= states['2023']
    regions = load('connecticut-ids')
    assert regions == load('connecticut-2024-ids')
    assert len(regions) == 9 and sum(int(entry['source_rows']) for entry in regions) == 720
    assert [entry['locationid'] for entry in regions] == [f'{code:05d}' for code in range(9110, 9200, 10)]
    dictionary = load('dictionary-three-measures')
    assert {entry['measureid'] for entry in dictionary} == MEASURES
    print('6 county estimates, 102 year-by-jurisdiction rows, 9 Connecticut codes per checked release, and 3 dictionary records verified')


if __name__ == '__main__':
    validate_requests()
    validate_releases()
    validate_county_and_coverage()
