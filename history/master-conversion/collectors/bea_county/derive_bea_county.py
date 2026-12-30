"""Build and validate lossless long tables from saved BEA county form responses."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
from html import unescape
import io
import json
from pathlib import Path
import re
import shutil

from bea_county_jobs import JOBS

BASE_HEAD = 'd1db3f7ec34940baad1c7e9d8958a92805aba7b2'
RELEASE = 'December 2, 2026'
INITIAL_LABEL = 'first-2025-12'
CITATION = 'Source: U.S. Bureau of Economic Analysis'
TERMS = 'reproduction.html'
YEARS = tuple(range(2017, 2026))
INVENTORY_NAME = 'cainc30-line-inventory'
DEFINITIONS = {
    'cainc1-personal-income': ('Personal income', 'thousands of current dollars', 3149),
    'cagdp1-real-gdp': ('Real Gross Domestic Product (GDP)', 'thousands of chained 2017 dollars', 3127),
    'cagdp1-current-dollar-gdp': ('Current-dollar Gross Domestic Product (GDP)', 'thousands of current dollars', 3127),
    'cainc30-income-maintenance': ('Income maintenance benefits', 'thousands of current dollars', 3149),
    'cainc30-unemployment-insurance': ('Unemployment insurance compensation', 'thousands of current dollars', 3149),
    'cainc30-retirement-and-other': ('Retirement and other', 'thousands of current dollars', 3149),
}
PUBLISHER_NAMES = {'20': 'CAINC1', '533': 'CAGDP1', '12': 'CAINC30'}
EXPECTED_OBSERVED = (3113, 3113, 3113, 3114, 3114, 3114, 3114, 3115, 3115)
CT_LEGACY = {f'09{code:03d}' for code in range(1, 16, 2)}
CT_REGIONS = {f'09{code:03d}' for code in range(110, 191, 10)}
NUMBER = re.compile(r'-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)\Z')
TAG = re.compile(r'<[^>]+>')
LONG_FIELDS = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end',
               'variable', 'value_as_published', 'value', 'value_flag', 'source_release',
               'source_geo_name', 'source_row_number', 'source_column_number',
               'source_cell_indentation', 'source_cell_style', 'source_sha256')
SOURCE_CONTEXT = ('source_row_number', 'geo_code', 'source_geo_name',
                  'code_indentation', 'code_style', 'name_indentation', 'name_style')


def read_json(path):
    """Load BEA JSON or a local receipt."""
    return json.loads(path.read_bytes())


def write_json(path, payload):
    """Write stable, readable provenance and validation metadata."""
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def digest(path):
    """Hash the immutable bytes without parsing them."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def copy_evidence(evidence, output, filename):
    """Verify saved publisher bytes against the successful request receipt."""
    receipt = read_json(evidence / (filename + '.json'))
    original = evidence / filename
    assert receipt['status'] == 200
    assert receipt['bytes'] == original.stat().st_size and receipt['sha256'] == digest(original)
    shutil.copyfile(original, output / filename)
    assert digest(output / filename) == receipt['sha256']
    return receipt


def table_from_response(document):
    """Extract exactly one native table from the nested form response."""
    assert document['Id'] == 70
    table_prompts = []
    for step in document['Steps']:
        for prompt in step['Prompts']:
            if prompt['Name'] == 'Selected_Income_data':
                table_prompts.append(prompt)
    assert len(table_prompts) == 1
    return json.loads(json.loads(table_prompts[0]['PromtData'])['Table'])


def format_text(markup):
    """Read visible metadata text while retaining the original markup separately."""
    return unescape(TAG.sub('', markup)).strip()


def census_sets(reference):
    """Load existing row 1 county lists for an observation-year identifier diagnostic."""
    codes_by_year = {}
    for year in YEARS:
        source = reference / f'annual-geographies-{year}.csv.gz'
        with gzip.open(source, 'rt', encoding='utf-8') as stream:
            codes = set()
            for line in stream:
                if line.startswith('county,'):
                    codes.add(line.split(',', 2)[1])
        assert '01001' in codes and len(codes) > 3100
        codes_by_year[year] = codes
    return codes_by_year


def classify_geo(code, name):
    """Label publisher combination areas without remapping them to component counties."""
    if code == '15901' or code.startswith('519'):
        assert '+' in name
        return 'county_combination'
    if code in CT_REGIONS:
        return 'county_equivalent'
    return 'county'


def write_csv(path, fields, records):
    """Write a deterministic compressed CSV without altering any published cell strings."""
    with gzip.GzipFile(filename='', mode='wb', fileobj=path.open('wb'), mtime=0) as payload:
        with io.TextIOWrapper(payload, encoding='utf-8', newline='') as text:
            writer = csv.writer(text)
            writer.writerow(fields)
            writer.writerows(records)


def cell(value, indentation, style):
    """Recreate the native JSON cell fields."""
    return {'CV': value, 'IL': indentation, 'CS': style}


def reconstruct(output, job):
    """Rebuild the full inner publisher table, including layout and footnotes, from derived files."""
    context = read_json(output / f'{job}.layout.json')
    rebuilt = context['table_metadata']
    rebuilt['Data_Rows'] = [context['header_row']]
    with gzip.open(output / f'{job}.geo-layout.csv.gz', 'rt', encoding='utf-8', newline='') as stream:
        for record in csv.DictReader(stream):
            assert int(record['source_row_number']) == len(rebuilt['Data_Rows'])
            rebuilt['Data_Rows'].append([
                cell(record['geo_code'], record['code_indentation'], record['code_style']),
                cell(record['source_geo_name'], record['name_indentation'], record['name_style']),
            ])
    with gzip.open(output / f'{job}.long.csv.gz', 'rt', encoding='utf-8', newline='') as stream:
        for record in csv.DictReader(stream):
            source_row = rebuilt['Data_Rows'][int(record['source_row_number'])]
            assert len(source_row) == int(record['source_column_number'])
            assert source_row[0]['CV'] == record['geo_code']
            assert source_row[1]['CV'] == record['source_geo_name']
            assert record['source_sha256'] == context['source_sha256']
            source_row.append(cell(record['value_as_published'],
                                   record['source_cell_indentation'], record['source_cell_style']))
    return rebuilt


def make_sidecar(output, job, receipt, snapshot):
    """Record transport, release, byte integrity, and precise execution provenance."""
    name = job + '.json'
    data = {
        'source_row': 36, 'source_name': 'BEA county personal income',
        'source_address': receipt['address'], 'request': receipt['request_body'],
        'retrieved_utc': receipt['utc'], 'sha256': receipt['sha256'],
        'file_name': name, 'file_bytes': receipt['bytes'], 'release': RELEASE,
        'status_in_source': '2025 new; no provisional or final label stated.',
        'terms_file': {'path': 'documentation/' + TERMS,
                       'sha256': digest(output / 'documentation' / TERMS), 'accepted': False},
        'native_geography': 'BEA county, county equivalent, or combination area',
        'native_time_step': 'annual', 'coverage_start': '2017', 'coverage_end': '2025',
        'collector': {'path': 'bea_county_jobs.py', 'commit': 'Uncommitted private production execution',
                      'base_repository_commit': BASE_HEAD,
                      'script_sha256': digest(Path(__file__).with_name('bea_county_jobs.py')),
                      'transport_sha256': digest(Path(__file__).with_name('bea_capture.py'))},
        'snapshot': snapshot, 'manual_steps': 'None. Public signed-out iTable form.',
        'notes': CITATION + '. Original JSON web form response. See table-specific layout for footnotes.'
    }
    write_json(output / (name + '.sidecar.json'), data)


def derive_series(evidence, output, job, snapshot, reference):
    """Reshape one series and test row counts, value flags, geography, and the reconstruction."""
    filename = job + '.json'
    receipt = copy_evidence(evidence, output, filename)
    body = dict(json.loads(receipt['request_body'])['data'])
    table_id, line, _, _ = JOBS[job]
    assert body['TableId'] == table_id and body['Statistic'] == line
    assert body['Unit_of_measure'] == 'Levels' and body['State'] == body['Area'] == 'XX'
    make_sidecar(output, job, receipt, snapshot)
    document = read_json(output / filename)
    table = table_from_response(document)
    heading, *areas = table['Data_Rows']
    title, unit, row_count = DEFINITIONS[job]
    assert table['Title'].startswith(PUBLISHER_NAMES[table_id] + ' ')
    assert table['Description'] == 'County' and table['Sub_Title'].count(title) == 1
    assert len(areas) == row_count and int(table['Number_Of_Rows']) == len(areas) + 1
    assert int(table['Number_Of_Header_Rows']) == 1 and int(table['Number_Of_Columns']) == len(heading)
    assert [item['CV'] for item in heading[:2]] == ['GeoFIPS', 'GeoName']
    assert tuple(int(format_text(item['CV'])) for item in heading[2:]) == YEARS
    assert int(table['Number_Of_Footnotes']) == len(table['Foot_Notes'])
    footnotes = [note['CV'] for note in table['Foot_Notes']]
    assert any(RELEASE in note and 'new statistics for 2025' in note for note in footnotes)
    assert '(NA) Not available.' in footnotes
    if 'chained' in unit:
        assert 'Thousands of chained 2017 dollars' in table['Sub_Title']
    else:
        assert 'Thousands of dollars' in table['Sub_Title']
        assert job == 'cagdp1-current-dollar-gdp' or any('thousands of current dollars' in note for note in footnotes)

    long_rows, location_rows, codes = [], [], set()
    counts = {year: Counter() for year in YEARS}
    exceptions = {year: {} for year in YEARS}
    unavailable_codes = {year: {} for year in YEARS}
    for source_row, area in enumerate(areas, 1):
        assert len(area) == len(heading)
        code, name = area[0]['CV'], area[1]['CV']
        assert re.fullmatch(r'[0-9]{5}', code) and code not in codes and name
        codes.add(code)
        geotype = classify_geo(code, name)
        location_rows.append((source_row, code, name, area[0]['IL'], area[0]['CS'], area[1]['IL'], area[1]['CS']))
        for column, year in enumerate(YEARS, 2):
            native = area[column]
            published_value = native['CV']
            if NUMBER.fullmatch(published_value):
                value = published_value.replace(',', '')
                flag = 'observed'
            else:
                assert published_value == '(NA)', (job, code, year, published_value)
                value = ''
                flag = 'missing_in_source'
                unavailable_codes[year][code] = name
            counts[year][flag] += 1
            if code not in reference[year] and (flag == 'observed' or geotype == 'county_combination'):
                exceptions[year][code] = name
            if code in CT_LEGACY:
                assert (flag == 'observed') == (year < 2024)
            if code in CT_REGIONS:
                assert (flag == 'observed') == (year >= 2024)
            long_rows.append((geotype, code, '', f'{year}-01-01', f'{year}-12-31', job,
                              published_value, value, flag, RELEASE, name, source_row, column,
                              native['IL'], native['CS'], receipt['sha256']))
    assert CT_LEGACY | CT_REGIONS <= codes
    assert tuple(counts[year]['observed'] for year in YEARS) == EXPECTED_OBSERVED
    assert len(long_rows) == len(areas) * len(YEARS)
    assert sum(counts[year]['missing_in_source'] for year in YEARS) == sum(row[6] == '(NA)' for row in long_rows)
    assert not any(row[8] == 'suppressed_by_source' for row in long_rows)
    write_csv(output / f'{job}.long.csv.gz', LONG_FIELDS, long_rows)
    write_csv(output / f'{job}.geo-layout.csv.gz', SOURCE_CONTEXT, location_rows)
    metadata = dict(table)
    del metadata['Data_Rows']
    write_json(output / f'{job}.layout.json', {'source_sha256': receipt['sha256'],
                                              'table_metadata': metadata, 'header_row': heading})
    assert reconstruct(output, job) == table

    variable = {'bea_table': PUBLISHER_NAMES[table_id], 'bea_line': line,
                'source_name': title, 'source_subtitle': table['Sub_Title'], 'units': unit,
                'source_footnotes': footnotes,
                'source_sha256': receipt['sha256']}
    stats = {'records': len(long_rows), 'unique_native_codes': len(codes),
             'annual_counts': counts, 'unavailable_codes_by_year': unavailable_codes,
             'observed_or_combination_codes_outside_same_year_census': exceptions,
             'suppressed_by_source': 0, 'roundtrip': 'identical parsed native table',
             'original_bytes': receipt['bytes'], 'source_sha256': receipt['sha256']}
    return variable, stats


def build(evidence, output, reference, snapshot):
    """Prepare an append-only package for coordinator integration, independent of live Git."""
    output.mkdir()
    docs = output / 'documentation'
    docs.mkdir()
    for name in ('www-robots.txt', 'apps-robots.txt', TERMS, INVENTORY_NAME + '.json'):
        receipt = copy_evidence(evidence, docs, name)
        write_json(docs / (name + '.sidecar.json'), receipt)
    reference_codes = census_sets(reference)
    variables, issues = {}, {}
    for job in DEFINITIONS:
        variables[job], issues[job] = derive_series(evidence, output, job, snapshot, reference_codes)
        print(job, issues[job]['records'], 'roundtrip PASS', flush=True)
    write_json(output / 'variables.json', variables)
    write_json(output / 'issues.json', {
        'series': issues, 'geography_vintage': 'Not assigned uniformly. See the publisher geography footnotes.',
        'reference_check': 'Compared observed and combination-area codes against existing Census row 1 by observation year. These diagnostic mismatches do not change codes or values. Unavailable source codes are listed separately.',
        'transfer_limits': 'CAINC35 remains separate and stops in 2022. CAINC30 broad lines are not replacements for unavailable program detail.',
        'citation': CITATION,
    })
    files = {}
    for path in sorted(output.rglob('*')):
        if path.is_file():
            files[path.relative_to(output).as_posix()] = digest(path)
    write_json(output / 'additions-manifest.json', {'files': files, 'snapshot': snapshot})
    manifest = read_json(output / 'additions-manifest.json')['files']
    assert set(manifest) == set(files)
    for name, expected in manifest.items():
        assert digest(output / name) == expected
    print(f'SHA-256 and manifest PASS: {len(files)} files', flush=True)


def main():
    """Choose only private output, and read the registered Census reference in place."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, default=Path('evidence'))
    parser.add_argument('--output', type=Path, default=Path('bea_county_additions'))
    parser.add_argument('--census-reference', type=Path, required=True)
    parser.add_argument('--snapshot', default=INITIAL_LABEL)
    args = parser.parse_args()
    assert args.output.resolve().is_relative_to(Path.cwd())
    build(args.evidence, args.output, args.census_reference, args.snapshot)


if __name__ == '__main__':
    main()
