"""Reshape national Census change notes and both Connecticut crosswalk formats."""
import argparse
import csv
import gzip
import io
import json
from collections import Counter
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER

COUNTS = {'2011_2013': 1697, '2014_2020': 4841, '2021': 376, '2022': 1752,
          '2023': 196, '2024': 104, '2025': 224}
CHANGE_COLUMNS = ('State', 'Entity Name', 'Entity Code', 'Type of Change', 'Effective Date',
                  'Effective Year', 'Effective Month', 'Effective Day', 'Description of Change',
                  'Source of Change', 'Date Submitted', 'ANSI Code')
CROSSWALK = 'ct_cou_to_cousub_crosswalk'
CROSS_COLUMNS = ('STATEFP', 'OLD_COUNTYFP', 'OLD_COUNTY_NAMELSAD', 'NEW_COUNTYFP',
                 'NEW_COUNTY_NAMELSAD', 'COUSUBFP', 'OLD_COUSUB_GEOID', 'NEW_COUSUB_GEOID',
                 'COUSUB_NAMELSAD', 'COUSUBNS', 'COUSUB_LSAD', 'COUSUB_FUNCSTAT', 'COUSUB_CLASSFP')
TABLE = 'geography_changes.csv.gz'
HEADER = LONG_HEADER + ('source_file', 'source_row')


def workbook_rows(path):
    """Read every used row, including the glossary and cached formula results."""
    with ZipFile(path) as archive:
        strings = [''.join(item.itertext()) for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))]
        sheet = ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
        rows = []
        for row in sheet.findall('.//{*}sheetData/{*}row'):
            number = int(row.get('r'))
            while len(rows) < number - 1:
                rows.append([])
            cells = []
            for cell in row:
                element = cell.find('{*}v')
                if element is None:
                    assert cell.find('{*}f') is None and cell.find('{*}is') is None
                    continue
                assert cell.get('r') == f'{chr(65+len(cells))}{number}'
                assert cell.get('t') in ('s', 'str')
                cells.append(strings[int(element.text)] if cell.get('t') == 's' else element.text)
            rows.append(cells)
    return rows


def parsed(path):
    """Retain header spelling, blank lines and footer rows separately from observations."""
    cross = path.stem == CROSSWALK
    if path.suffix == '.xlsx':
        rows = workbook_rows(path)
    else:
        encoding = 'latin1' if '2011_2013' in path.name else 'utf-8-sig'
        with path.open(encoding=encoding, newline='') as stream:
            rows = list(csv.reader(stream, delimiter='|', quoting=csv.QUOTE_MINIMAL if cross else csv.QUOTE_NONE))
    header = rows[0]
    if cross:
        assert tuple(field.splitlines()[0] for field in header) == CROSS_COLUMNS
        observations = rows[1:175]
        footer = rows[175:]
        assert sum(record == ['GLOSSARY'] for record in footer) == 1
        assert len(footer) in (10, 11) and all(len(record) <= 1 for record in footer)
    else:
        release = path.stem.removeprefix('national_gcn_')
        columns = tuple(field.replace('_', ' ') for field in header)
        assert columns == (CHANGE_COLUMNS[:-1] if release == '2011_2013' else CHANGE_COLUMNS)
        assert len(rows) == COUNTS[release] + 1
        observations = rows[1:]
        footer = []
    assert all(len(record) == len(header) for record in observations)
    return header, observations, footer


def effective_day(record):
    """Verify both date representations. Never invent the day for March 00, 1970."""
    month, day, year = map(int, record[4].replace('/', '-').split('-'))
    assert [year, month, day] == list(map(int, record[5:8]))
    if day == 0:
        assert record[4] == '03/00/1970'
        return ''
    return date(year, month, day).isoformat()


def derive(label):
    """Write a reversible table indexed by original file and row, then check it."""
    directory = SNAPSHOTS / label / 'row_01'
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    names = sorted(directory.glob('national_gcn_*.txt'))
    if int(manifest['end_month'][:4]) >= 2022:
        names.extend(directory / (CROSSWALK + suffix) for suffix in ('.txt', '.xlsx'))
    layouts = {}
    variables = {}
    flags = Counter()
    extents = {}
    issues = Counter()
    with TemporaryDirectory() as temporary:
        stage = Path(temporary)
        with (stage / TABLE).open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf8', newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(HEADER)
                for path in names:
                    sidecar = json.loads(path.with_name(path.name + '.sidecar.json').read_text())
                    checksum = digest(path.read_bytes())
                    assert checksum == sidecar['sha256'] == manifest['files'][path.name]
                    header, observations, footer = parsed(path)
                    layouts[path.name] = dict(header=header, footer=footer, rows=len(observations), input_sha256=checksum)
                    cross = path.stem == CROSSWALK
                    glossary = {}
                    for line in footer:
                        if line and ' = ' in line[0]:
                            term, definition = line[0].split(' = ', 1)
                            glossary[term] = definition
                    years = []
                    for number, record in enumerate(observations, 2):
                        if cross:
                            geo_type = 'county_subdivision'
                            identifier = record[6]
                            assert identifier == record[0] + record[1] + record[5]
                            assert record[7] == record[0] + record[3] + record[5]
                            start, end = '2022-01-01', '2022-12-31'
                        else:
                            geo_type = 'geographic_entity'
                            identifier = record[2]
                            start = end = effective_day(record)
                            years.append(int(record[5]))
                            issues['unknown_day'] += int(not start)
                            issues['missing_code'] += int(not identifier.strip())
                        for column, cell in zip(header, record, strict=True):
                            variable = column.splitlines()[0]
                            term = variable.removeprefix('OLD_').removeprefix('NEW_')
                            if term.startswith('COUSUB_') and term not in glossary:
                                term = term.removeprefix('COUSUB_')
                            definition = glossary.get(term, column)
                            variables[variable] = dict(variable=variable, source_name=column, definition=definition,
                                unit='text', notes='Source column label where no separate glossary definition is provided.')
                            flag = 'observed' if cell else 'missing_in_source'
                            flags[flag] += 1
                            numeric = cell if column.replace('_',' ') in CHANGE_COLUMNS[5:8] else ''
                            writer.writerow((geo_type, identifier, '', start, end, variable, cell, numeric, flag,
                                             sidecar['release'], path.name, number))
                    if years:
                        extents[path.name] = [min(years), max(years)]
        # Read values only from the new long table to reconstruct every numbered row.
        with gzip.open(stage / TABLE, 'rt', newline='') as stream:
            reader = csv.DictReader(stream)
            assert tuple(reader.fieldnames) == HEADER
            for path in names:
                header, observations, footer = parsed(path)
                rebuilt = [layouts[path.name]['header']]
                for number in range(2, len(observations)+2):
                    values = []
                    for column in header:
                        entry = next(reader)
                        variable = entry['variable']
                        assert variable in variables and variable == column.splitlines()[0]
                        assert (entry['source_file'], entry['source_row']) == (path.name, str(number))
                        assert entry['value_flag'] != 'suppressed_by_source'
                        values.append(entry['value_as_published'])
                    rebuilt.append(values)
                rebuilt.extend(layouts[path.name]['footer'])
                assert rebuilt == [header] + observations + footer
            assert next(reader, None) is None
        save_json(stage / 'geography-changes-layouts.json', layouts)
        save_json(stage / 'geography-changes-variables.json', variables)
        save_json(stage / 'geography-changes-issues.json', dict(flags=flags, issues=issues, effective_year_ranges=extents,
            notes=['No documented suppression marker. Geography vintage is not stated separately from event or transition year.',
                   'Entity Code is text within State. It is not a national county identifier. Retain repeated entities and distinct events.',
                   'Leave ISO dates absent for an unknown day. Preserve the original date and all date fragments.',
                   'The crosswalk carries old and new subdivision identifiers. geo_code retains the old identifier; no county allocation is performed.',
                   '2022 dates label the Connecticut transition year, not a day of boundary change. Both formats and their glossary rows are retained.']))
        for path in stage.iterdir():
            target = directory / path.name
            checksum = digest(path.read_bytes())
            if target.exists():
                assert checksum == digest(target.read_bytes())
            else:
                target.write_bytes(path.read_bytes())
            manifest['files'][target.name] = checksum
        save_json(manifest_path, manifest)
    print(flags, issues, extents)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
