"""Validate Medicaid test evidence and record fields offline."""

import hashlib
import json
import re
from datetime import date, datetime
from decimal import Decimal
from urllib.parse import urlsplit

from probe import AGENT, LIMIT, MAPBOX_PATTERN, ROOT, request_plan, sensitive, verify_terms

EXPECTED_FIELDS = (
    'Row', 'Source', 'Official pages', 'Routes', 'Barrier', 'Terms files', 'Terms result', 'Automated access',
    'Attribution wording', 'Test fetch', 'Native geography', 'Area covered', 'Native time step',
    'First and last period', 'Collection period held', 'Release schedule', 'Revisions', 'History kept',
    'Suppression', 'Definition breaks', 'Size', 'Rate limits', 'Needs from Luke', 'Result',
)
EXPECTED_STATE_CODES = set('01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56'.split())


def load_json(identifier):
    """Parse a preserved JSON response."""
    return json.loads((ROOT / 'evidence' / (identifier + '.txt')).read_bytes())


def validate_requests():
    """Verify provenance, size, screening, requested shape and the host delay."""
    metadata_dir = ROOT / 'requests'
    plan = request_plan()
    assert len(plan) == 23 and {path.stem for path in metadata_dir.glob('*.json')} == set(plan)
    timestamps = []
    for identifier, (method, address) in plan.items():
        metadata = json.loads((metadata_dir / (identifier + '.json')).read_bytes())
        assert metadata['address'] == address and metadata['method'] == method and metadata['status'] == 200
        assert metadata['user_agent'] == AGENT and not metadata.get('error')
        assert urlsplit(address).hostname == 'data.cms.gov'
        timestamps.append(datetime.fromisoformat(metadata['utc']))
        if method == 'HEAD':
            assert identifier == 'csv-headers' and not metadata['body_saved']
            assert metadata['content_length'] is None and metadata['content_type'] == 'text/csv'
            body = b''
        else:
            assert metadata['body_saved'] and 'quarantine' not in metadata
            body = (ROOT / metadata['body_path']).read_bytes()
            if metadata['content_length'] is not None:
                assert len(body) == int(metadata['content_length'])
        assert len(body) == metadata['bytes'] and len(body) <= LIMIT
        assert hashlib.sha256(body).hexdigest() == metadata['sha256']
        assert not MAPBOX_PATTERN.search(body) and not sensitive(body)
    timestamps.sort()
    for preceding, following in zip(timestamps, timestamps[1:]):
        assert (following - preceding).total_seconds() >= 10
    print('Confirmed 22 original GET bodies, one header-only reply, hashes, cap, and 10-second spacing.')


def validate_data():
    """Verify the exact geography, sample measures, projections and release inventory."""
    catalog = verify_terms()
    assert catalog['modified'] == '2026-06-11'
    assert (date.fromisoformat(catalog['modified']) - date(2024, 12, 31)).days == 527
    assert catalog['accrualPeriodicity'] == 'R/P1Y'
    dated_resources = load_json('resources')['data']
    assert dated_resources == load_json('latest-resources')['data'] and len(dated_resources) == 3
    assert dated_resources[0]['fileSize'] == 41882695
    dictionary = load_json('dictionary')['data']['fields']
    sample, = load_json('county-test')
    assert len(sample) == len(dictionary) == 14
    assert set(sample) == {field['name'] for field in dictionary}
    assert (sample['Year'], sample['Geo_Lvl'], sample['Geo_Cd'], sample['Plan_Type']) == ('2024', 'County', '01001', 'All')
    numerator = Decimal(sample['Tot_Opioid_Clms'])
    denominator = Decimal(sample['Tot_Clms'])
    precision = Decimal('0.01')
    assert (numerator * 100 / denominator).quantize(precision) == Decimal(sample['Opioid_Prscrbng_Rate'])
    assert (Decimal(sample['LA_Tot_Opioid_Clms']) * 100 / numerator).quantize(precision) == Decimal(sample['LA_Opioid_Prscrbng_Rate'])
    assert sample['Opioid_Prscrbng_Rate_5Y_Chg'] == ''
    for identifier in ('national-years', 'alabama-state-years', 'county-years'):
        first = 2020 if identifier == 'county-years' else 2013
        assert [int(row['Year']) for row in load_json(identifier)] == list(range(2024, first - 1, -1))
    for year in range(2017, 2020):
        assert load_json(f'county-{year}-presence') == [{'Year': str(year)}]
    for geography in ('county', 'zip'):
        assert load_json(geography + '-earliest') == [{'Year': '2016'}]
        assert load_json(geography + '-latest') == [{'Year': '2024'}]
    states = load_json('state-coverage')
    assert len(states) == 51 and {state['Geo_Cd'] for state in states} == EXPECTED_STATE_CODES
    assert load_json('stats') == {'found_rows': 597297, 'total_rows': 597297}
    print('Confirmed catalog permission, release metadata, county measures, year projections, state projection and API total.')


def validate_record():
    """Check all record fields, links and publication artifact screening."""
    record = (ROOT / 'record.md').read_text()
    fields = dict(re.findall(r'^\| ([^|]+?) \| ([^|]+?) \|$', record, flags=re.M))
    assert fields.pop("Field") == "Finding"
    assert set(fields) == set(EXPECTED_FIELDS)
    definitions = dict(re.findall(r'^\[([^\]]+)\]: (https://\S+)$', record, flags=re.M))
    references = re.findall(r'\]\[([^\]]+)\]', record)
    assert set(references) <= set(definitions)
    for target in re.findall(r'\]\(([^)#]+)\)', record):
        assert (ROOT / target).is_file(), target
    for path in ROOT.rglob('*'):
        if path.is_file():
            assert path.stat().st_size <= LIMIT and not MAPBOX_PATTERN.search(path.read_bytes()), path.name
    print('Confirmed all 24 access-record fields, resolved evidence links, and no Mapbox pattern in worker artifacts.')


if __name__ == '__main__':
    validate_requests()
    validate_data()
    validate_record()
