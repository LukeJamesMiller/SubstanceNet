"""Reshape NCHS edition tables without assigning years in force or resolving overlapping areas."""
from collections import Counter
import csv
import gzip
import io
import json

from census_gazetteer import digest, save_json
from check_gazetteer_codes import county_codes
from derive_gazetteer import LONG_HEADER
from access_validate_nchs import read_workbook, WORKBOOK_COLUMNS, CSV_COLUMNS

TABLE = 'classifications-{}.csv.gz'
POPULATION = {'CBSA 2012 pop', 'County 2012 pop', 'CBSAPOP', 'CTYPOP'}
SCHEMES = {'2013 code', '2006 code', '1990-based code', 'CODE2023'}
FLAG = 'unspecified_source_marker'
NOT_STATED = 'not stated'


def rows(path, year):
    """Read every published field as text, leaving absent workbook cells empty."""
    if year == '2013':
        records = []
        for record in read_workbook(path):
            records.append([record.get(column, '') for column in 'ABCDEFGHI'])
        return WORKBOOK_COLUMNS, records
    with path.open(encoding='latin1', newline='') as stream:
        reader = csv.reader(stream, strict=True)
        assert tuple(next(reader)) == CSV_COLUMNS
        records = list(reader)
        assert len(records) == 3156 and all(len(record) == len(CSV_COLUMNS) for record in records)
        return CSV_COLUMNS, records


def build_tables(directory, files, snapshot):
    """Generate the long tables and check their reconstruction against both parsed originals."""
    issues, dictionary, inputs = {}, {}, {}
    for year, filename in files.items():
        path = directory / filename
        inputs[filename] = digest(path.read_bytes())
        assert inputs[filename] == json.loads((directory / (filename+'.sidecar.json')).read_text())['sha256']
        headings, records = rows(path, year)
        flags, codes = Counter(), set()
        table = directory / TABLE.format(year)
        with table.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as archive:
            with io.TextIOWrapper(archive, encoding='utf-8', newline='') as text:
                writer = csv.writer(text)
                writer.writerow(LONG_HEADER)
                for record in records:
                    # A separator preserves both native unpadded components without collisions.
                    code = record[0] if year == '2013' else '_'.join(record[:2])
                    assert code not in codes
                    codes.add(code)
                    for heading, cell in zip(headings, record, strict=True):
                        flag = 'missing_in_source' if cell == '' else FLAG if cell == '.' else 'observed'
                        flags[flag] += 1
                        number = cell if cell.isascii() and cell.isdigit() and heading in POPULATION | SCHEMES else ''
                        # Edition-based categories do not have published dates of validity.
                        writer.writerow(('county', code, NOT_STATED, '', '', heading, cell, number, flag, year))
        with gzip.open(table, 'rt', encoding='utf-8', newline='') as text:
            reader = csv.DictReader(text)
            for record in records:
                for heading, cell in zip(headings, record, strict=True):
                    rebuilt = next(reader)
                    assert rebuilt['variable'] == heading and rebuilt['value_as_published'] == cell
            assert next(reader, None) is None
        dictionary[year] = {name: dict(source_name=name, definition=name, unit='people' if name in POPULATION
                                 else 'classification code' if name in SCHEMES else 'identifier or label',
                                 note='Header as published. Further field definition not supplied in file.') for name in headings}
        information = dict(input_sha256=inputs[filename], records=len(records), cells=sum(flags.values()), flags=flags,
            periods='Edition labels are not dates of validity. Population reference dates are not supplied except for the 2012 population columns.',
            geography='Geographic vintage not stated. No county code, source value or boundary was replaced.',
            suppression='No suppression marker documented. Literal periods have unspecified meaning.')
        if year == '2023':
            reference = snapshot / 'row_01/all-geocodes-v2023.xlsx'
            if reference.exists():
                census = county_codes(reference)
                unmatched = []
                for code in sorted(codes):
                    state, county = code.split('_')
                    if state.zfill(2) + county.zfill(3) not in census:
                        unmatched.append(code)
                information['outside_2023_census_roster_by_fips_components'] = unmatched
            information['connecticut'] = 'Eight counties and nine planning regions in the same edition.'
        else:
            information['reference_check'] = 'No 2013 reference in the row 1 annual workbook inventory.'
        issues[year] = information
        print(year, len(records), 'records;', flags, flush=True)
    save_json(directory / 'variables.json', dictionary)
    save_json(directory / 'issues.json', {FLAG: 'A literal period without documented meaning.', 'editions': issues})
    save_json(directory / 'inputs.json', inputs)
