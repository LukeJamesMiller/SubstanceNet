"""Collect and validate the Census Vintage 2020 July update in a private output directory."""

import argparse
from collections import Counter
import csv
from datetime import UTC, datetime
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
from urllib.error import HTTPError
from urllib.request import Request, build_opener
import sys

FILENAME = 'co-est2020.csv'
ADDRESS = ('https://www2.census.gov/programs-surveys/popest/datasets/'
           '2010-2020/counties/totals/' + FILENAME)
LAYOUT = Path('access_test/row_02/evidence/co-est2020.pdf')
LAYOUT_SHA256 = '7608aae5d0426e2afa86baa2c405b73c7b58daaf213bfd8119521259f3593588'
ROSTER_NAME = 'all-geocodes-v2020.xlsx'
GEO_VINTAGE = '2020'
RELEASE = 'Vintage 2020 (July 2021 update)'
CREDIT = 'Source: U.S. Census Bureau, Population Division'
KEYS = ('SUMLEV', 'REGION', 'DIVISION', 'STATE', 'COUNTY', 'STNAME', 'CTYNAME')
DERIVED_HEADER = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end',
                  'variable', 'value_as_published', 'value', 'value_flag', 'source_release',
                  'source_record', 'source_sha256', *KEYS)
MEASURES = {
    'CENSUS2010POP': ('4/1/2010 resident total Census 2010 population', '2010-04-01'),
    'ESTIMATESBASE2010': ('4/1/2010 resident total population estimates base', '2010-04-01'),
}
for estimate_year in range(2010, 2020):
    MEASURES[f'POPESTIMATE{estimate_year}'] = (
        f'7/1/{estimate_year} resident total population estimate', f'{estimate_year}-07-01')
MEASURES['POPESTIMATE042020'] = ('4/1/2020 resident total population estimate', '2020-04-01')
MEASURES['POPESTIMATE2020'] = ('7/1/2020 resident total population estimate', '2020-07-01')
HEADER = (*KEYS, *MEASURES)
MARKER_CODES = {'02063', '02066'}
COLLECTOR_PATH = 'collectors/census_population_april_2020.py'
RECEIPT_NAME = FILENAME + '.download.json'
SIDECAR_NAME = FILENAME + '.sidecar.json'
TABLE_NAME = 'co-est2020.long.csv.gz'
DICTIONARY_NAME = 'co-est2020-dictionary.json'
ISSUES_NAME = 'co-est2020-issues.json'
CHECKS_NAME = 'co-est2020-checks.json'
DELTA_NAME = 'co-est2020-manifest-additions.json'
EXPECTED_COUNTS = {'state': 51, 'county': 3143}


def write_json(path, record):
    """Write UTF-8 metadata with a terminal newline."""
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def hash_file(path):
    """Compute the SHA-256 of a local staged file."""
    return sha256(path.read_bytes()).hexdigest()


def fetch(destination, agent, redirect_handler, screen, timeout):
    """Make one whole-file request, retaining a receipt even for an HTTP failure."""
    receipt_path = destination / RECEIPT_NAME
    assert not receipt_path.exists(), 'An attempt is already recorded; do not retry unchanged'
    request = Request(ADDRESS, headers={'User-Agent': agent, 'Accept-Encoding': 'identity'})
    receipt = {'address': ADDRESS, 'method': 'GET', 'range': 'none', 'started_utc': datetime.now(UTC).isoformat()}
    try:
        with build_opener(redirect_handler()).open(request, timeout=timeout) as response:
            receipt.update(status=response.status, content_type=response.headers.get('Content-Type'),
                           content_length=response.headers.get('Content-Length'),
                           retrieved_utc=datetime.now(UTC).isoformat())
            payload = response.read()
            receipt['retrieved_utc'] = datetime.now(UTC).isoformat()
            receipt.update(file_bytes=len(payload), sha256=sha256(payload).hexdigest())
            assert response.status == 200 and payload
            assert receipt['content_length'] is None or int(receipt['content_length']) == len(payload)
            screen(payload)
            assert payload.startswith(b'SUMLEV,'), 'Unexpected CSV signature'
            (destination / FILENAME).write_bytes(payload)
    except HTTPError as error:
        receipt.update(status=error.code, error_type=type(error).__name__, reason=str(error.reason),
                       content_type=error.headers.get('Content-Type'))
        raise
    except Exception as error:
        receipt.update(error_type=type(error).__name__)
        raise
    finally:
        write_json(receipt_path, receipt)


def population_value(field, text):
    """Retain the publisher's X without classifying it as suppression."""
    if text == 'X':
        assert field == 'CENSUS2010POP'
        return '', 'area_not_yet_formed'
    assert re.fullmatch(r'[0-9]+', text), (field, text)
    return text, 'observed'


def geography(keys):
    """Validate native text identifiers and keep state records distinct."""
    level, region, division, state, county, state_name, county_name = keys
    assert re.fullmatch(r'[1-4]', region) and re.fullmatch(r'[1-9]', division)
    assert re.fullmatch(r'[0-9]{2}', state) and re.fullmatch(r'[0-9]{3}', county)
    assert state_name and county_name and state != '72'
    assert level in ('040', '050') and (county == '000') == (level == '040')
    if level == '040':
        assert state_name == county_name
        return 'state', state
    return 'county', state + county


def derive(original, table, checksum):
    """Reshape the ordered stock fields and carry every native descriptor unchanged."""
    with original.open(encoding='latin1', newline='') as source, table.open('wb') as binary:
        reader = csv.reader(source, strict=True)
        assert tuple(next(reader)) == HEADER
        with gzip.GzipFile(filename='', mode='wb', fileobj=binary, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as output:
                writer = csv.writer(output)
                writer.writerow(DERIVED_HEADER)
                for position, record in enumerate(reader, 1):
                    assert len(record) == len(HEADER)
                    keys = record[:len(KEYS)]
                    geo_type, identifier = geography(keys)
                    for field, text in zip(MEASURES, record[len(KEYS):], strict=True):
                        date = MEASURES[field][1]
                        value, flag = population_value(field, text)
                        writer.writerow((geo_type, identifier, GEO_VINTAGE, date, date, field, text,
                                         value, flag, RELEASE, position, checksum, *keys))


def verify(original, table, checksum, roster):
    """Rebuild every parsed original row from the persisted derived file, checking metadata as well."""
    counts = Counter()
    flags = Counter()
    county_ids = set()
    state_ids = set()
    marker_ids = set()
    with original.open(encoding='latin1', newline='') as source, gzip.open(
            table, 'rt', encoding='utf-8', newline='') as output:
        reader = csv.reader(source, strict=True)
        cells = csv.reader(output, strict=True)
        header = tuple(next(reader))
        assert header == HEADER and tuple(next(cells)) == DERIVED_HEADER
        for position, record in enumerate(reader, 1):
            rebuilt_values = []
            for field in MEASURES:
                cell = next(cells)
                geo_type, identifier, vintage, start, end, variable, text, value, flag, release, ordinal, source_hash = cell[:12]
                keys = cell[12:]
                if not rebuilt_values:
                    record_keys = keys
                    seen = state_ids if geo_type == 'state' else county_ids
                    assert identifier not in seen, identifier
                    seen.add(identifier)
                    counts[geo_type] += 1
                assert keys == record_keys
                assert geography(keys) == (geo_type, identifier) and vintage == GEO_VINTAGE
                assert variable == field and start == end == MEASURES[variable][1]
                assert (value, flag) == population_value(field, text)
                assert (release, ordinal, source_hash) == (RELEASE, str(position), checksum)
                flags[flag] += 1
                if flag == 'area_not_yet_formed':
                    marker_ids.add(identifier)
                rebuilt_values.append(text)
            assert record_keys + rebuilt_values == record, position
        assert next(cells, None) is None
    outside = sorted(county_ids - roster)
    missing = sorted({code for code in roster if not code.startswith('72')} - county_ids)
    assert not outside and not missing, (outside, missing)
    assert state_ids == {code[:2] for code in county_ids}
    assert counts == EXPECTED_COUNTS and marker_ids == MARKER_CODES
    assert flags['area_not_yet_formed'] == 2 and flags['suppressed_by_source'] == 0
    assert sum(flags.values()) == sum(counts.values()) * len(MEASURES)
    return dict(native_records=counts, measure_fields=len(MEASURES), flags=flags,
                rows_reconstructed=sum(counts.values()), derived_rows=sum(flags.values()),
                april_2020_rows=sum(counts.values()), county_codes_outside_2020_roster=outside,
                missing_county_codes_in_50_states_and_dc=missing,
                original_suppression_markers=0, derived_suppression_flags=0,
                area_not_yet_formed_codes=sorted(marker_ids), header_fields=len(header))


def package(arguments, repository, destination, notices, screen):
    """Build sidecar, reproducible table, documentation and a collision-free manifest delta."""
    from check_gazetteer_codes import county_codes

    original = destination / FILENAME
    receipt_path = destination / RECEIPT_NAME
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    checksum = hash_file(original)
    assert receipt['address'] == ADDRESS and receipt['status'] == 200 and receipt['range'] == 'none'
    assert receipt['sha256'] == checksum and receipt['file_bytes'] == original.stat().st_size
    assert not receipt.get('error_type')
    assert hash_file(repository / LAYOUT) == LAYOUT_SHA256
    layout_receipt = json.loads((repository / LAYOUT.with_suffix('.pdf.json')).read_text(encoding='utf-8'))
    assert layout_receipt['sha256'] == LAYOUT_SHA256
    snapshot = repository / 'snapshots' / arguments.snapshot
    roster = snapshot / 'row_01' / ROSTER_NAME
    roster_manifest = json.loads((roster.parent / 'manifest.json').read_text(encoding='utf-8'))
    roster_hash = hash_file(roster)
    assert roster_manifest['files'][roster.name] == roster_hash
    revision = subprocess.check_output(['git', '-C', str(repository), 'rev-parse', 'HEAD'], text=True).strip()
    sidecar = dict(source_row=2, source_name='Census county population estimates', source_address=ADDRESS,
                   request='GET; no query; no Range header', retrieved_utc=receipt['retrieved_utc'],
                   sha256=checksum, file_name=FILENAME, file_bytes=receipt['file_bytes'],
                   release=RELEASE, status_in_source='not stated', terms_file=notices,
                   native_geography='state and county or statistical equivalent (January 1, 2020 boundaries)',
                   native_time_step='dated population stocks: April 1, 2010; July 1, 2010–2020; April 1, 2020',
                   coverage_start='2010-04-01', coverage_end='2020-07-01',
                   collector=dict(path=COLLECTOR_PATH, commit=revision,
                                  revision_scope='read-only repository at packaging; worker script not committed',
                                  script_sha256=hash_file(Path(__file__))), snapshot=arguments.snapshot,
                   manual_steps='none', notes=CREDIT + '. POPESTIMATE042020 is a 2010 Census-based estimate, not a 2020 Census count or the July 1 estimate.')
    assert all(sidecar.values())
    write_json(destination / SIDECAR_NAME, sidecar)
    table = destination / TABLE_NAME
    derive(original, table, checksum)
    checks = verify(original, table, checksum, county_codes(roster))
    dictionary = {}
    for field, (definition, date) in MEASURES.items():
        dictionary[field] = dict(source_name=field, definition=definition, unit='persons',
                                 period_start=date, period_end=date,
                                 note='2010 Census-based estimate, not a decennial count.'
                                 if field == 'POPESTIMATE042020' else 'Publisher stock date.')
    write_json(destination / DICTIONARY_NAME,
               dict(attribution=CREDIT, layout=layout_receipt['address'], layout_sha256=LAYOUT_SHA256,
                    geo_vintage=GEO_VINTAGE, source_sha256=checksum, variables=dictionary))
    write_json(destination / ISSUES_NAME,
               dict(attribution=CREDIT, release=RELEASE, source_sha256=checksum,
                    geography='51 state/statistical-equivalent rows and 3,143 county/statistical-equivalent rows. No Puerto Rico rows. Boundaries are dated January 1, 2020. No attribution or aggregation was applied.',
                    timing='All 14 population measures are point-in-time stocks. No monthly series. POPESTIMATE042020 is dated April 1, 2020, not July 1. ESTIMATESBASE2010 and CENSUS2010POP both have April 1, 2010 dates and are different measures.',
                    marker=dict(flag='area_not_yet_formed', source_text='X', field='CENSUS2010POP',
                                count=2, measure_cell_denominator=checks['derived_rows'],
                                meaning='The Alaska county equivalents formed after the 2010 Census. This is not suppression. Raw X is retained with an empty numeric value.'),
                    source_geography_note='The publisher also notes that former Bedford city, Virginia, is not an independent county-equivalent in this vintage. Its population is part of Bedford County for the estimates base and July estimates.'))
    checks.update(source_sha256=checksum, roster_sha256=roster_hash, attribution=CREDIT,
                  terms='Saved bulk terms and robots verified against their receipts. Route allowed. Q-001; no Data API activity or term acceptance.',
                  content_length_matched=receipt['file_bytes'] == int(receipt['content_length']))
    write_json(destination / CHECKS_NAME, checks)
    names = (FILENAME, RECEIPT_NAME, SIDECAR_NAME, TABLE_NAME, DICTIONARY_NAME, ISSUES_NAME, CHECKS_NAME)
    existing_manifest = snapshot / 'row_02' / 'manifest.json'
    if existing_manifest.is_file():
        registered = json.loads(existing_manifest.read_text(encoding='utf-8'))['files']
        assert not set(names).intersection(registered), 'Snapshot already registers a staged pathname'
    additions = {}
    for name in names:
        path = destination / name
        screen(path.read_bytes())
        additions[name] = hash_file(path)
    with gzip.open(table, 'rb') as uncompressed:
        screen(uncompressed.read())
    assert additions[FILENAME] == sidecar['sha256'] == checksum
    delta = dict(snapshot=arguments.snapshot, end_month=arguments.end_month, source_row=2, files=additions)
    write_json(destination / DELTA_NAME, delta)
    screen((destination / DELTA_NAME).read_bytes())
    for name, expected in json.loads((destination / DELTA_NAME).read_text(encoding='utf-8'))['files'].items():
        assert hash_file(destination / name) == expected, name
    print(json.dumps(checks, ensure_ascii=False), flush=True)


def main():
    """Use existing read-only policy tools with an explicitly private destination."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('end_month')
    parser.add_argument('--repository', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--saved-original', action='store_true', help='Validate using the local download and receipt')
    parser.add_argument('--fetch-only', action='store_true', help='Checkpoint the original before parsing')
    arguments = parser.parse_args()
    repository = arguments.repository.resolve(strict=True)
    destination = arguments.output.resolve()
    assert not destination.is_relative_to(repository)
    assert re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', arguments.snapshot)
    assert arguments.end_month == '2025-12'
    assert not (arguments.saved_original and arguments.fetch_only)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(repository / 'collectors'))
    from census_gazetteer import DirectOnly, TIMEOUT
    from census_population import ROOT, USER_AGENT, policies, screen

    assert ROOT == repository
    destination.mkdir(parents=True, exist_ok=True)
    # This fills the first snapshot. Refresh and compare terms only for a new snapshot/update.
    current_terms = not (repository / 'snapshots' / arguments.snapshot / 'row_02' / 'manifest.json').exists()
    notices, rules = policies(current_terms and not arguments.saved_original)
    assert rules.can_fetch(USER_AGENT, ADDRESS)
    if not arguments.saved_original:
        fetch(destination, USER_AGENT, DirectOnly, screen, TIMEOUT)
    if arguments.fetch_only:
        return
    package(arguments, repository, destination, notices, screen)


if __name__ == '__main__':
    main()
