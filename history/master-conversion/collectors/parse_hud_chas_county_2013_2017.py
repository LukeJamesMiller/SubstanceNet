#!/usr/bin/env python3
"""Validate the Q-044 HUD 2013–2017 county archive and write lossless wide Parquet tables."""
import argparse
from collections import Counter
import csv
import hashlib
from io import BytesIO, TextIOWrapper
import json
from pathlib import Path, PurePosixPath
import re
from xml.etree import ElementTree
from zipfile import ZipFile

import pyarrow as arrow
from pyarrow import parquet

ARCHIVE_HASH = 'f9dc0beda076f427713ef58e0e6862ad5335460b866d8c425904684c5662066e'
ARCHIVE_BYTES = 19_350_516
EDITION = '2013thru2017'
DIRECTORY = '2013thru2017-050-csv/050/'
HEADERS = ('source', 'sumlevel', 'geoid', 'name', 'st', 'cnty')
DICTIONARY_ALIASES = {'name': 'NAME', 'st': 'ST', 'cnty': 'CTY'}
EXTRA_DICTIONARY_FIELDS = {'CONCIT', 'MCD', 'place', 'tract'}
STALE_SOURCE_DESCRIPTION = 'Identifies the data as being produced from the 2009-2013 American Community Survey. '
TABLE_WIDTHS = {'1': 504, '2': 504, '3': 180, '4': 132, '5': 264, '6': 350, '7': 532, '8': 272, '9': 152,
                '10': 264, '11': 180, '12': 432, '13': 204, '14A': 44, '14B': 44, '15A': 180, '15B': 180,
                '15C': 180, '16': 348, '17A': 48, '17B': 48, '18A': 208, '18B': 208, '18C': 208}
STATE_CODES = frozenset('01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 '
                        '31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56 72'.split())
ROSTER_SIZE = 3_220
MEASURE_COLUMNS = 5_522
CSV_ENCODING = 'cp1252'
COUNTY_SUMMARY_LEVEL = '050'
COUNTY_PREFIX = '05000US'
COVERAGE_START = '2013-01-01'
COVERAGE_END = '2017-12-31'
README_NAME = 'readme 2013-2017.docx'
WORKBOOK_NAME = 'CHAS data dictionary 13-17.xlsx'
SPREADSHEET_STRINGS = 'xl/sharedStrings.xml'
WORKBOOK_METADATA = 'xl/workbook.xml'
ALL_TABLES_XML = 'xl/worksheets/sheet2.xml'
EXPECTED_ERROR_FORMULA = 'CONCATENATE("Margin of error for estimate ",#REF!)'
EXPECTED_ERROR_VALUE = '#REF!'
EXPECTED_ERROR_COLUMNS = {f'T14B_moe{number}' for number in range(1, 20)}
WORD_BODY = 'word/document.xml'
WORD_NS = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
PUBLISHER_CREDIT = 'U.S. Department of Housing and Urban Development; U.S. Census Bureau, 2013–2017 ACS CHAS custom tabulations.'
PATTERNS = {
    'mapbox': rb'\b(?:sk|pk)\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{12,}\b',
    'github': rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})\b',
    'aws': rb'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'private_key': rb'-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----',
}


def require(condition, message):
    """Fail closed even under Python optimization."""
    if not condition:
        raise ValueError(message)


def checksum(path):
    """Hash a file without changing its bytes."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write_json(path, value):
    """Write a new UTF-8 metadata file without replacing an existing record."""
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False, sort_keys=True)
        stream.write('\n')


def scan_bytes(raw, location):
    """Check known credential patterns without exposing any matching content."""
    for label, pattern in PATTERNS.items():
        require(not re.search(pattern, raw), f'Credential pattern {label} in {location}; quarantine required')


def checked_office_members(raw, name):
    """Verify and scan every nested Office member, including embedded notices."""
    with ZipFile(BytesIO(raw)) as office:
        names = office.namelist()
        require(len(set(names)) == len(names) and office.testzip() is None, f'Invalid Office archive: {name}')
        contents = {}
        for member in names:
            body = office.read(member)
            scan_bytes(body, f'{name}/{member}')
            contents[member] = body
    return contents


def text_nodes(element, tag):
    """Concatenate the text runs that make up one publisher string."""
    return ''.join(node.text or '' for node in element.iter(tag))


def workbook_variables(workbook):
    """Read published All Tables entries without changing labels or definitions."""
    sheets = ElementTree.fromstring(workbook[WORKBOOK_METADATA]).findall('.//{*}sheet')
    require([sheet.get('name') for sheet in sheets][:2] == ['Readme', 'All Tables'],
            'Unexpected HUD workbook worksheet order')
    shared_strings = ElementTree.fromstring(workbook[SPREADSHEET_STRINGS])
    strings = [text_nodes(element, '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t')
               for element in shared_strings]
    require(any('data dictionary for the 2013-2017 CHAS data' in value for value in strings),
            'Workbook introduction does not confirm 2013–2017')
    rows = ElementTree.fromstring(workbook[ALL_TABLES_XML]).findall('.//{*}row')
    dictionary = {}
    error_entries = {}
    for row in rows:
        values = {}
        cached_errors = {}
        for cell in row.findall('./{*}c'):
            value = cell.find('./{*}v')
            if value is not None:
                column = cell.attrib['r'].rstrip('0123456789')
                formula = cell.find('./{*}f')
                if column == 'C' and cell.get('t') == 'e':
                    # Keep the published error and formula without trying to calculate or repair them.
                    require(value.text == EXPECTED_ERROR_VALUE and formula is not None and
                            formula.text == EXPECTED_ERROR_FORMULA, f'Unexpected workbook error: {cell.attrib["r"]}')
                    values[column] = value.text
                    cached_errors['Description 1'] = dict(cell=cell.attrib['r'], formula=formula.text,
                                                          cached_value=value.text, cell_type=cell.get('t'))
                else:
                    require(cell.get('t') == 's' and formula is None,
                            f'Unexpected workbook cell type: {cell.attrib["r"]}')
                    values[column] = strings[int(value.text)]
        if row.get('r') == '1':
            require(list(values.values()) == ['Column Name', 'Column Type', 'Description 1', 'Description 2',
                                              'Description 3', 'Description 4', 'Description 5', 'Census variable codes'],
                    'Unexpected HUD dictionary headings')
            continue
        name = values['A']
        require(name not in dictionary, f'Duplicate HUD dictionary entry: {name}')
        descriptions = {}
        for number, letter in enumerate('CDEFG', start=1):
            if letter in values:
                descriptions[f'Description {number}'] = values[letter]
        if 'H' in values:
            descriptions['Census variable codes'] = values['H']
        kind = values['B']
        if kind == 'header':
            unit = 'source metadata text'
            source_table = 'Header'
        else:
            measure = re.fullmatch(r'(T[0-9]+[A-C]?)_(est|moe)[0-9]+', name)
            require(measure is not None, f'Unexpected dictionary measure: {name}')
            source_table = measure.group(1)
            unit = 'same count unit as the corresponding estimate' if kind == 'MOE' else 'households or housing units, as defined by HUD'
        dictionary[name] = dict(source_name=name, source_table=source_table, column_type=kind, definition=descriptions, unit=unit)
        if cached_errors:
            require(name in EXPECTED_ERROR_COLUMNS and kind == 'MOE', f'Unexpected dictionary error entry: {name}')
            dictionary[name]['workbook_error_cells'] = cached_errors
            error_entries[name] = cached_errors
    require(len(dictionary) == 5_532, 'Unexpected HUD dictionary entry count')
    require(set(error_entries) == EXPECTED_ERROR_COLUMNS, 'Wrong workbook error entry set')
    return dictionary, error_entries


def parse_table(archive, table_id, width, output, dictionary):
    """Preserve and reconstruct each decoded CSV record in its published order."""
    member = f'{DIRECTORY}Table{table_id}.csv'
    raw = archive.read(member)
    scan_bytes(raw, member)
    with TextIOWrapper(BytesIO(raw), encoding=CSV_ENCODING, newline='') as stream:
        csv_rows = csv.reader(stream, strict=True)
        names = next(csv_rows)
        records = list(csv_rows)
    require(len(names) == width == len(set(names)) and tuple(names[:len(HEADERS)]) == HEADERS, f'Bad CSV header: {member}')
    require(len(records) == ROSTER_SIZE, f'Unexpected row count: {member}')
    metrics = names[len(HEADERS):]
    for ordinal, column in enumerate(metrics):
        half_width = len(metrics) // 2
        measure = 'est' if ordinal < half_width else 'moe'
        require(column == f'T{table_id}_{measure}{ordinal % half_width + 1}', f'Unexpected measure column: {column}')
        require(dictionary[column]['source_table'] == f'T{table_id}', f'Dictionary table mismatch for {column}')
        require((dictionary[column]['column_type'] == 'MOE') == (measure == 'moe'), f'Dictionary unit mismatch for {column}')
    states = Counter()
    geographies = {}
    non_unsigned_integer_cells = Counter()
    zeros = Counter()
    for position, record in enumerate(records, start=2):
        require(len(record) == width, f'Non-rectangular CSV: {member}:{position}')
        source, summary_level, geoid, name, state, county = record[:len(HEADERS)]
        require(source == EDITION and summary_level == COUNTY_SUMMARY_LEVEL, f'Unexpected edition or summary level: {member}:{position}')
        require(state in STATE_CODES and re.fullmatch('[0-9]{3}', county) and name and
                geoid == COUNTY_PREFIX + state + county and geoid not in geographies, f'Unexpected geography: {member}:{position}')
        geographies[geoid] = (state, county, name)
        states[state] += 1
        for ordinal, token in enumerate(record[len(HEADERS):]):
            if token == '0':
                kind = 'estimate' if ordinal < len(metrics) // 2 else 'margin_of_error'
                zeros[kind] += 1
            if not token.isascii() or not token.isdigit():
                non_unsigned_integer_cells[token] += 1
    require(set(states) == STATE_CODES, f'Missing state-equivalent code in {member}')
    columns = []
    for original_column in zip(*records, strict=True):
        columns.append(arrow.array(original_column, type=arrow.string()))
    native = arrow.Table.from_arrays(columns, names=names)
    metadata = dict(source_sha256=ARCHIVE_HASH, source_member=member, source_release=EDITION, source_credit=PUBLISHER_CREDIT,
                    geo_type='county', coverage_start=COVERAGE_START, coverage_end=COVERAGE_END, csv_encoding=CSV_ENCODING)
    native = native.replace_schema_metadata(metadata)
    target = output / f'Table{table_id}.parquet'
    parquet.write_table(native, target, compression='zstd')
    verified = parquet.read_table(target)
    require(verified.equals(native, check_metadata=True), f'Parquet columns or metadata changed in {member}')
    reconstructed = zip(*(column.to_pylist() for column in verified.columns), strict=True)
    for source_record, reconstructed_record in zip(records, reconstructed, strict=True):
        require(tuple(source_record) == reconstructed_record, f'Parquet source reconstruction mismatch in {member}')
    return dict(columns=width, estimate_columns=len(metrics) // 2, margin_of_error_columns=len(metrics) // 2,
                rows=len(records), zeros=dict(zeros), non_unsigned_integer_cells=dict(non_unsigned_integer_cells),
                published_cells=len(records) * width, measure_cells=len(records) * len(metrics),
                csv_member=member, csv_sha256=hashlib.sha256(raw).hexdigest(), parquet_file=target.name,
                parquet_bytes=target.stat().st_size, parquet_sha256=checksum(target)), names, geographies, states


def run(archive_path, output):
    """Run local checks and produce a new self-describing table set."""
    require(arrow.__version__ == '20.0.0', f'Expected PyArrow 20.0.0, got {arrow.__version__}')
    require(archive_path.stat().st_size == ARCHIVE_BYTES and checksum(archive_path) == ARCHIVE_HASH, 'Original ZIP size or hash mismatch')
    output.mkdir()
    member_inventory = {}
    variable_names = set()
    reports = {}
    baseline = None
    zeros = Counter()
    markers = Counter()
    with ZipFile(archive_path) as archive:
        expected = {DIRECTORY, DIRECTORY + WORKBOOK_NAME, DIRECTORY + README_NAME}
        for table_id in TABLE_WIDTHS:
            expected.add(f'{DIRECTORY}Table{table_id}.csv')
        require(len(archive.namelist()) == len(expected) and set(archive.namelist()) == expected and not archive.comment,
                'Unexpected HUD ZIP inventory or comment')
        require(archive.testzip() is None, 'Source ZIP CRC verification failed')
        for member in archive.infolist():
            member_inventory[member.filename] = dict(bytes=member.file_size, compressed_bytes=member.compress_size,
                                                    crc32=f'{member.CRC:08x}', zip_entry_timestamp=member.date_time)
        readme = checked_office_members(archive.read(DIRECTORY + README_NAME), README_NAME)
        workbook = checked_office_members(archive.read(DIRECTORY + WORKBOOK_NAME), WORKBOOK_NAME)
        definition, workbook_errors = workbook_variables(workbook)
        paragraphs = [text_nodes(para, WORD_NS + 't') for para in ElementTree.fromstring(readme[WORD_BODY]).iter(WORD_NS + 'p')]
        require(paragraphs[0] == '2013-2017 CHAS data' and '2013-2017 ACS data' in ' '.join(paragraphs), 'Release README does not confirm ACS 2013–2017')
        for table_id, width in TABLE_WIDTHS.items():
            report, names, geographies, states = parse_table(archive, table_id, width, output, definition)
            if baseline is None:
                baseline = geographies
            require(geographies == baseline, f'Different geography coverage in {report["csv_member"]}')
            variable_names.update(names)
            zeros.update(report['zeros'])
            markers.update(report['non_unsigned_integer_cells'])
            reports[PurePosixPath(report['csv_member']).name] = report
    require(len(variable_names) == MEASURE_COLUMNS + len(HEADERS), 'Unexpected total unique native column count')
    require(not markers, 'Unexpected non-digit or empty measure cells for the checked original')
    mapped_names = {DICTIONARY_ALIASES.get(name, name) for name in variable_names}
    require(set(definition) - mapped_names == EXTRA_DICTIONARY_FIELDS, 'Unexpected dictionary-only columns')
    require(definition['source']['definition']['Description 1'] == STALE_SOURCE_DESCRIPTION, 'Unexpected source description')
    dictionary = {name: definition[DICTIONARY_ALIASES.get(name, name)] for name in sorted(variable_names)}
    write_json(output / 'variable-dictionary.json', dictionary)
    write_json(output / 'data-issues.json', dict(
        native_time_step='pooled ACS five-year estimate, not annual or monthly',
        coverage_start=COVERAGE_START, coverage_end=COVERAGE_END, native_geography='county or county equivalent',
        geographic_boundary_vintage='not stated in bundled notices; no vintage-specific row 1 join asserted',
        native_geo_fields=list(HEADERS), county_code_validation='st + cnty equals the final five digits of native geoid',
        units='estimates for households or housing units; accompanying margins of error use the same count unit',
        county_rows_per_table=ROSTER_SIZE, county_rows_by_state_code=dict(states),
        distinct_counties=ROSTER_SIZE, state_equivalent_count=len(states),
        numeric_zero_cells=dict(zeros), nondigit_or_empty_measure_cells=dict(markers),
        suppression='The bundled county CSVs supplied no blank or non-digit measure tokens. Published zeros are retained as source strings and do not prove nonsuppression.',
        workbook_definition_errors=workbook_errors,
        separate_egis='The separate HUD eGIS snapshot remains undated; no edition inference or comparison was made.'))
    write_json(output / 'checks.json', dict(source_sha256=ARCHIVE_HASH, source_bytes=ARCHIVE_BYTES,
        archive_crc='passed (including both nested Office archives)', members=member_inventory,
        credential_scan='No Mapbox, GitHub, AWS access-key, or private-key patterns in unpacked ZIP/Office members.',
        tables=reports, total_tables=len(reports), total_records=sum(item['rows'] for item in reports.values()),
        total_published_cells=sum(item['published_cells'] for item in reports.values()),
        total_measure_cells=sum(item['measure_cells'] for item in reports.values()),
        reconstruction='Every header column and decoded cell matched after reading each Parquet artifact back; original CSV byte representation is retained in the ZIP.',
        readme_paragraphs=paragraphs, workbook_definition_errors=workbook_errors, workbook_source_description=STALE_SOURCE_DESCRIPTION,
        observation_period_note="The workbook source-field description says 2009–2013. The workbook introduction, bundled README and all native source cells confirm 2013–2017; the conflicting description is preserved verbatim."))


def main():
    """Accept explicit paths and never write beyond the new output directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('output', type=Path)
    options = parser.parse_args()
    run(options.original, options.output)


if __name__ == '__main__':
    main()
