"""Validate and stage saved CDC AtlasPlus county HIV map data without network access."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

REPOSITORY = Path(__file__).resolve().parents[1]
RECEIPTS = REPOSITORY / 'collection_records/cdc-atlasplus/county-map'
INPUT = REPOSITORY / 'snapshots/first-2025-12/row_24'
MAP_NAME = 'county-hiv-map-original.json'
SELECTOR_NAME = 'county-hiv-map-selectors-original.json'
MAP_RECEIPT = 'map-request-receipt.json'
SELECTOR_RECEIPT = 'selector-request-receipt.json'
TABLE = 'county-hiv-diagnoses.csv.gz'
RELEASE = 'CDC AtlasPlus live county map response (retrieved 2026-12-10 UTC)'
CREDIT = ('Centers for Disease Control and Prevention. NCHHSTP AtlasPlus. '
          'https://www.cdc.gov/nchhstp/about/atlasplus.html. Accessed December 10, 2026. '
          'The originals are available free from CDC. CDC does not endorse SubstanceNet. '
          'Derived outputs are SubstanceNet calculations.')
BASE = 'ff62436d481ee140d4af6571e0f42747888de944'
STUDY_YEARS = range(2017, 2026)
ALL_YEARS = range(2008, 2027)
COUNTY_LEVEL = 1003
MEASURES = {
    'v': ('Rate', 'diagnoses per 100,000 population'),
    'lci': ('Rate 95% CI, lower', 'diagnoses per 100,000 population'),
    'uci': ('Rate 95% CI, upper', 'diagnoses per 100,000 population'),
    'case_lci': ('Cases 95% CI, lower', 'diagnoses'),
    'case_uci': ('Cases 95% CI, upper', 'diagnoses'),
    'rse': ('RSE', 'percent'),
    'num': ('Cases', 'diagnoses'),
    'den': ('Population', 'persons'),
}
EXPECTED_SELECTION = {1: 203, 30: 300, 2: 546, 5: 551, 6: 601, 7: 650, 8: 801,
                      50: COUNTY_LEVEL, 100: 1101, 101: 1110, 102: 1116, 103: 1132}
COLUMNS = ['geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
           'value_as_published', 'value', 'value_flag', 'source_release', 'source_period_status',
           'source_record_id', 'source_geo_id', 'source_geo_label', 'source_year_id',
           'source_flag_id', 'source_selector_flag_label']
CREDENTIAL_PATTERN = re.compile(rb'\b(?:sk\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}|gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[A-Za-z0-9_]{30,})')


def file_hash(path):
    """Hash an immutable file without changing it."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def unique_pairs(pairs):
    """Fail instead of losing a duplicated JSON key."""
    unique = {}
    for key, value in pairs:
        assert key not in unique, key
        unique[key] = value
    return unique


def load_verified(path, receipt_path):
    """Check the saved receipt and parse the exact data bytes."""
    receipt = json.loads(receipt_path.read_bytes())
    body = path.read_bytes()
    assert receipt['status'] == 200 and receipt['method'] == 'GET'
    assert receipt['content_type'].startswith('application/json')
    assert receipt['bytes'] == len(body) and receipt['sha256'] == file_hash(path)
    assert not CREDENTIAL_PATTERN.search(body)
    return json.loads(body, parse_float=Decimal, object_pairs_hook=unique_pairs), receipt


def dump_json(path, document):
    """Write plain UTF-8 provenance and validation records."""
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def value_flag(field, value, source_flag, year):
    """Keep release qualification distinct from publisher null and suppression codes."""
    if value is not None:
        return 'provisional' if year <= 2024 else 'preliminary_by_source'
    if field in ('num', 'v') and source_flag == 405:
        return 'suppressed_by_source'
    if field == 'num' and source_flag == 407:
        return 'suppressed_by_source'
    if field in ('num', 'v', 'den') and source_flag in (402, 407, 408):
        return 'unavailable_by_source'
    return 'missing_in_source'


def stage_table(map_rows, year_by_id, labels):
    """Unpivot the whole response, retaining source IDs, labels, flags and JSON null text."""
    totals = Counter()
    with (OUTPUT / TABLE).open('wb') as raw_output:
        with gzip.GzipFile(filename='', mode='wb', fileobj=raw_output, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text_output:
                writer = csv.DictWriter(text_output, fieldnames=COLUMNS)
                writer.writeheader()
                for source_id, record in map_rows.items():
                    geography = labels[record['3']]
                    year = year_by_id[record['2']]
                    period_status = 'provisional' if year <= 2024 else 'preliminary'
                    for field in MEASURES:
                        value = record[field]
                        flag = value_flag(field, value, record['sup'], year)
                        published = 'null' if value is None else str(value)
                        writer.writerow(dict(
                            geo_type='county', geo_code=geography['fips'], geo_vintage='',
                            period_start=f'{year}-01-01', period_end=f'{year}-12-31', variable=field,
                            value_as_published=published, value='' if value is None else published,
                            value_flag=flag, source_release=RELEASE, source_period_status=period_status,
                            source_record_id=source_id, source_geo_id=record['3'], source_year_id=record['2'],
                            source_geo_label=geography['name'], source_flag_id=record['sup'],
                            source_selector_flag_label=labels[record['sup']]['name']))
                        totals[flag] += 1
    return dict(totals)


def verify_round_trip(map_rows, year_by_id, labels):
    """Rebuild every record and check identifiers, numeric strings and flags against the raw JSON."""
    rebuilt = {}
    with gzip.open(OUTPUT / TABLE, 'rt', encoding='utf-8', newline='') as input_stream:
        reader = csv.DictReader(input_stream)
        assert reader.fieldnames == COLUMNS
        for line in reader:
            record_id = line['source_record_id']
            source_record = map_rows[record_id]
            field = line['variable']
            year_id = int(line['source_year_id'])
            geography_id = int(line['source_geo_id'])
            flag_id = int(line['source_flag_id'])
            year = year_by_id[year_id]
            geography = labels[geography_id]
            value = json.loads(line['value_as_published'], parse_float=Decimal)
            assert line['value_as_published'] == ('null' if value is None else str(source_record[field]))
            assert line['value'] == ('' if value is None else line['value_as_published'])
            assert line['value_flag'] == value_flag(field, source_record[field], flag_id, year)
            assert line['geo_type'] == 'county' and not line['geo_vintage']
            assert line['geo_code'] == geography['fips'] and line['source_geo_label'] == geography['name']
            assert line['source_selector_flag_label'] == labels[flag_id]['name']
            assert line['source_period_status'] == ('provisional' if year <= 2024 else 'preliminary')
            assert line['source_release'] == RELEASE
            assert line['period_start'] == f'{year}-01-01' and line['period_end'] == f'{year}-12-31'
            current = rebuilt.setdefault(record_id, {'2': year_id, '3': geography_id, 'sup': flag_id})
            assert (current['2'], current['3'], current['sup']) == (year_id, geography_id, flag_id)
            assert field not in current and field in MEASURES
            current[field] = value
    assert rebuilt == map_rows


def row_one_comparison(repository, annual, labels):
    """List source codes absent in Census observation-year lists, not inferred vintage matches."""
    snapshot = repository / 'snapshots/first-2025-12/row_01'
    comparison = {}
    for year in STUDY_YEARS:
        path = snapshot / f'annual-geographies-{year}.csv.gz'
        with gzip.open(path, 'rt', encoding='utf-8', newline='') as stream:
            census_codes = {row['geo_code'] for row in csv.DictReader(stream) if row['geo_type'] == 'county'}
        assert census_codes and all(re.fullmatch(r'\d{5}', code) for code in census_codes)
        publisher_codes = {labels[geo]['fips'] for geo in annual[year]['geographies']}
        comparison[year] = {'row_1_sha256': file_hash(path), 'census_codes': len(census_codes),
                            'map_codes_absent_from_observation_year_reference': sorted(publisher_codes - census_codes),
                            'reference_codes_absent_from_map': sorted(census_codes - publisher_codes)}
    return comparison


def prepare(repository):
    """Verify coverage and stage files with provenance for coordinator integration."""
    native_map, map_receipt = load_verified(INPUT / MAP_NAME, RECEIPTS / MAP_RECEIPT)
    selector, selector_receipt = load_verified(INPUT / SELECTOR_NAME, RECEIPTS / SELECTOR_RECEIPT)
    request_ids = parse_qs(urlsplit(map_receipt['url']).query)['VIDs'][0].split(',')
    assert set(native_map) == {'mapid', 'selection_criteria', 'map_data'}
    assert native_map['mapid'] == 15
    assert len(native_map['selection_criteria']) == len(EXPECTED_SELECTION)
    assert {item['vid']: item['id'] for item in native_map['selection_criteria']} == EXPECTED_SELECTION
    assert set(request_ids) - {'539'} == set(map(str, EXPECTED_SELECTION.values())) - {'546'}
    assert len(request_ids) == len(EXPECTED_SELECTION) and '539' in request_ids
    labels = {item['id']: item for item in selector['varvals']}
    assert len(labels) == len(selector['varvals'])
    year_by_id = {item['id']: int(item['name']) for item in labels.values()
                  if item['vtid'] == 2 and re.fullmatch(r'\d{4}', item['name'])}
    county_ids = {item['id'] for item in labels.values() if item.get('geoLevel') == COUNTY_LEVEL}
    assert len(county_ids) == len({labels[geo]['fips'] for geo in county_ids}) == 3241
    map_rows = native_map['map_data']
    assert len(map_rows) == 61427
    annual = defaultdict(lambda: {'geographies': set(), 'source_flag_counts': Counter(),
                                  'numeric_measure_counts': Counter()})
    for source_id, record in map_rows.items():
        assert source_id.isdecimal()
        assert set(record) == set(MEASURES) | {'2', '3', 'sup'}
        geography = record['3']
        assert geography in county_ids and re.fullmatch(r'\d{5}', labels[geography]['fips'])
        period = annual[year_by_id[record['2']]]
        assert geography not in period['geographies']
        period['geographies'].add(geography)
        source_flag = record['sup']
        assert source_flag in (400, 402, 405, 407, 408) and labels[source_flag]['vtid'] == 4
        period['source_flag_counts'][source_flag] += 1
        for field in MEASURES:
            value = record[field]
            if value is not None:
                assert type(value) in (int, Decimal) and value >= 0
                if field in ('num', 'den'):
                    assert type(value) is int
                period['numeric_measure_counts'][field] += 1
        # Suppressed and unavailable counts are not reconstructed from rates or denominators.
        presence = tuple(record[field] is not None for field in ('num', 'v', 'den'))
        assert presence in {400: {(True, True, True)}, 402: {(True, False, False)},
                            405: {(False, False, True), (False, False, False)},
                            407: {(False, False, False)}, 408: {(False, False, False)}}[source_flag]
    assert sorted(annual) == list(ALL_YEARS)
    reference_geos = annual[2024]['geographies']
    assert len(reference_geos) == 3233
    assert all(period['geographies'] == reference_geos for period in annual.values())
    assert annual[2025]['numeric_measure_counts'] == {'num': 2043}
    assert set(annual[2025]['source_flag_counts']) == {402, 405, 407, 408}

    coverage_check = row_one_comparison(repository, annual, labels)
    reference_records = repository / 'access_test/row_24'
    access_sample, = reference_records.glob('*/evidence/hiv-table.body')
    sample_receipt = json.loads(access_sample.with_suffix('.json').read_bytes())
    assert sample_receipt['status'] == 200 and sample_receipt['sha256'] == file_hash(access_sample)
    sample, = json.loads(access_sample.read_bytes())['sourcedata']
    matching_record, = (row for row in map_rows.values() if (row['2'], row['3']) == (545, 5266))
    assert labels[5266]['fips'] == '06037'
    assert [matching_record[field] for field in ('sup', 'v', 'num', 'den')] == [
        sample[3], Decimal(str(sample[8])), sample[9], sample[10]]

    flags = stage_table(map_rows, year_by_id, labels)
    verify_round_trip(map_rows, year_by_id, labels)
    raw_suppressed_cells = sum(2 * period['source_flag_counts'][405] + period['source_flag_counts'][407]
                               for period in annual.values())
    assert flags['suppressed_by_source'] == raw_suppressed_cells
    assert sum(flags.values()) == len(map_rows) * len(MEASURES)

    state_sidecar_path = repository / 'snapshots/first-2025-12/row_24/acute-hepatitis-c-2017.json.sidecar.json'
    state_metadata = json.loads(state_sidecar_path.read_bytes())
    technical_notes = next(item for item in state_metadata['documentation'] if 'getFootnotes' in item['address'])
    for item in [*state_metadata['terms_file'], technical_notes]:
        assert file_hash(repository / item['path']) == item['sha256']
    terms = state_metadata['terms_file']
    counts_by_year = {}
    for year, period in sorted(annual.items()):
        counts_by_year[year] = {'county_year_rows': len(period['geographies']),
                                'in_study_period': year in STUDY_YEARS,
                                'source_flag_counts': dict(period['source_flag_counts']),
                                'numeric_measure_counts': dict(period['numeric_measure_counts'])}
    dump_json(OUTPUT / 'county-hiv-issues.json', dict(
        map_selection_criteria=native_map['selection_criteria'], map_selection_id=native_map['mapid'],
        raw_years='2008–2026; 2017–2025 study window', rows=len(map_rows),
        study_period_rows=sum(len(annual[year]['geographies']) for year in STUDY_YEARS),
        counts_by_year=counts_by_year, flags_all_years=flags,
        flags={'preliminary_by_source': 'Numerical value published in a CDC preliminary period (2025 or 2026).',
               'unavailable_by_source': 'Null where the source marks the measure unavailable. Raw row code retained.',
               'suppressed_by_source': 'Null count or rate suppressed in the map; source code retained; no numerical fill.',
               'missing_in_source': 'Source JSON null with no field-specific suppression or unavailable status assigned.'},
        selector_geographies_absent_all_years=[labels[geo] for geo in sorted(county_ids - reference_geos)],
        geography_vintage='Not verified; no vintage assigned. The following comparison is diagnostic only.',
        census_observation_year_comparison=coverage_check,
        notes=['Study years do not establish separate publication dates or archived releases.',
               'The 2025 source publishes preliminary counts only. It has no numeric rates or populations.',
               'Do not backfill from state HIV or hepatitis; do not infer suppressed data or crosswalk geographies.',
               'Response selection metadata says 2024 despite the 2017 request ID; row year IDs determine coverage.'],
        credit=CREDIT))
    dictionary = {field: {'source_json_field': field, 'published_display_name': label, 'unit': unit}
                  for field, (label, unit) in MEASURES.items()}
    dump_json(OUTPUT / 'county-hiv-dictionary.json', dict(
        product='HIV diagnoses (residence at diagnosis), ages 13 years and older; all races/ethnicities; both sexes; all transmission categories.',
        credit=CREDIT, variables=dictionary, technical_notes=technical_notes,
        identifier_notes='FIPS is text from the CDC map selectors. The row-level source flag is not a universal per-measure status.'))
    dump_json(OUTPUT / 'county-hiv-derived-inputs.json', dict(
        derived=TABLE, derived_sha256=file_hash(OUTPUT / TABLE), rows=sum(flags.values()), credit=CREDIT,
        inputs={MAP_NAME: map_receipt['sha256'], SELECTOR_NAME: selector_receipt['sha256']},
        round_trip='All 61,427 map records, all fields reassembled and equal. Header metadata retained in original and issue record.',
        county_check='All geography code strings match CDC selectors; Census observation-year diagnostic recorded; vintage-specific check unresolved.',
        suppression_check={'raw_suppressed_measure_cells': raw_suppressed_cells,
                           'derived_suppressed_flags': flags['suppressed_by_source']},
        sample_check='Saved Los Angeles 06037, 2023 independent access test agrees for count, rate, population and source flag.'))
    print(f'Verified {len(map_rows)} native records, {sum(flags.values())} derived cells and {raw_suppressed_cells} suppressed count/rate cells.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output', type=Path, help='New directory outside the repository')
    OUTPUT = cli.parse_args().output.resolve()
    assert not OUTPUT.is_relative_to(REPOSITORY)
    OUTPUT.mkdir(parents=True, exist_ok=False)
    prepare(REPOSITORY)
