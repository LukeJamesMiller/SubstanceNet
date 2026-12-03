"""Produce and verify the long county inventory without trimming published cells."""

import argparse
import csv
import gzip
import io
import json
import re
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from census_gazetteer import SNAPSHOTS, digest, save_json

LAYOUT = 'https://www.census.gov/programs-surveys/geography/technical-documentation/records-layout/gaz-record-layouts.2025.html'
DEFINITIONS = {
    'USPS': ('United States Postal Service State Abbreviation', 'code'),
    'GEOID': ('Geographic Identifier - fully concatenated geographic code (State FIPS and County FIPS)', 'code'),
    'GEOIDFQ': ('Fully qualified geographic identifier - used to join to data.census.gov data tables', 'code'),
    'ANSICODE': ('American National Standards Institute code', 'code'),
    'NAME': ('Name', 'text'),
    'ALAND': ('Land Area (square meters) - Created for statistical purposes only', 'square meters'),
    'AWATER': ('Water Area (square meters) - Created for statistical purposes only', 'square meters'),
    'ALAND_SQMI': ('Land Area (square miles) - Created for statistical purposes only', 'square miles'),
    'AWATER_SQMI': ('Water Area (square miles) - Created for statistical purposes only', 'square miles'),
    'INTPTLAT': ('Latitude (decimal degrees) First character is blank or "-" denoting North or South latitude respectively', 'decimal degrees'),
    'INTPTLONG': ('Longitude (decimal degrees) First character is blank or "-" denoting East or West longitude respectively', 'decimal degrees'),
}
LONG_HEADER = ('geo_type', 'geo_code', 'geo_vintage', 'period_start', 'period_end', 'variable',
               'value_as_published', 'value', 'value_flag', 'source_release')
COUNTS = {2016: 3220, 2017: 3220, 2018: 3220, 2019: 3220, 2020: 3221, 2021: 3221,
          2022: 3222, 2023: 3222, 2024: 3222, 2025: 3222}
TABLE = 'gazetteer.csv.gz'


def parse(path):
    """Split the original text by its vintage-specific delimiter; preserve padding."""
    year = int(path.name[:4])
    with ZipFile(path) as archive:
        member, = archive.namelist()
        encoding = 'latin-1' if year <= 2017 else 'utf-8'
        lines = archive.read(member).decode(encoding).splitlines()
    delimiter = '|' if year >= 2025 else '\t'
    columns = lines[0].rstrip().split(delimiter)
    expected = list(DEFINITIONS)
    if year < 2025:
        expected.remove('GEOIDFQ')
    assert columns == expected
    records = [line.split(delimiter) for line in lines[1:]]
    assert len(records) == COUNTS[year]
    identifiers = set()
    for record in records:
        assert len(record) == len(columns) and re.fullmatch('[0-9]{5}', record[1])
        identifiers.add(record[1])
    assert len(identifiers) == len(records)
    return columns, records


def write_table(staging, paths):
    """Give every cell its own row, including codes, names and original spaces."""
    flags = Counter()
    with (staging / TABLE).open('wb') as output:
        with gzip.GzipFile(filename='', fileobj=output, mode='wb', mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
                writer = csv.writer(text)
                writer.writerow(LONG_HEADER)
                for path in paths:
                    year = path.name[:4]
                    columns, records = parse(path)
                    for record in records:
                        for column, cell in zip(columns, record, strict=True):
                            number = ''
                            if DEFINITIONS[column][1] not in ('code', 'text') and cell.strip():
                                assert re.fullmatch(r'[+-]?\d+(\.\d*)?', cell.strip())
                                number = cell.strip()
                            flag = 'observed' if cell.strip() else 'missing_in_source'
                            flags[flag] += 1
                            writer.writerow(('county', record[1], year, year + '-01-01', year + '-12-31',
                                             column, cell, number, flag, year))
    return flags


def verify_table(staging, paths):
    """Pivot each ordered group of cells back to one row and compare with the source."""
    with gzip.open(staging / TABLE, 'rt', encoding='utf-8', newline='') as text:
        reader = csv.DictReader(text)
        assert tuple(reader.fieldnames) == LONG_HEADER
        for path in paths:
            columns, records = parse(path)
            for record in records:
                rebuilt = []
                for column in columns:
                    cell = next(reader)
                    assert cell['variable'] == column and column in DEFINITIONS
                    assert cell['source_release'] == path.name[:4] and cell['geo_code'] == record[1]
                    rebuilt.append(cell['value_as_published'])
                assert rebuilt == record
        assert next(reader, None) is None


def derive(label):
    """Verify the source manifest and stage the generated files before extending it."""
    directory = SNAPSHOTS / label / 'row_06'
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    for filename, checksum in manifest['files'].items():
        assert digest((directory / filename).read_bytes()) == checksum
    paths = sorted(directory.glob('*.zip'))
    assert paths
    with TemporaryDirectory(dir=directory.parent) as temporary:
        staging = Path(temporary)
        flags = write_table(staging, paths)
        verify_table(staging, paths)
        inputs = {path.name: manifest['files'][path.name] for path in paths}
        save_json(staging / 'derived-inputs.json', {'table': TABLE, 'input_sha256': inputs})
        dictionary = []
        for column, (definition, unit) in DEFINITIONS.items():
            dictionary.append(dict(variable=column, source_name=column, definition=definition, unit=unit,
                                   reference=LAYOUT, note='GEOIDFQ starts in 2025.' if column == 'GEOIDFQ' else 'No conversion.'))
        save_json(staging / 'variables.json', dictionary)
        issues = ['# Census Gazetteer county file: data issues', '', 'Source: U.S. Census Bureau, Gazetteer Files.', '',
                  'Each annual inventory describes geographic definitions, not monthly observations. The ISO dates label the vintage year; they do not date a survey or a boundary change.',
                  'Coordinates are internal points, not necessarily centroids. No distances or densities were calculated.',
                  'The 2020 inventory follows decennial geography. Connecticut planning regions replace counties in the 2022 inventory. No records were moved between vintages.',
                  'Codes and names are labels, not measurements. Their numeric value field is empty. Original padding remains in value_as_published.',
                  '', '| Vintage | County records |', '|---|---:|']
        for path in paths:
            year = int(path.name[:4])
            issues.append(f'| {year} | {COUNTS[year]} |')
        issues.append(f"\nObserved: {flags['observed']}. Blank: {flags['missing_in_source']}. No suppression marker is documented or identified.")
        (staging / 'issues.md').write_text('\n'.join(issues) + '\n')
        for generated in sorted(staging.iterdir()):
            checksum = digest(generated.read_bytes())
            target = directory / generated.name
            if target.exists():
                assert digest(target.read_bytes()) == checksum
            else:
                generated.rename(target)
            manifest['files'][target.name] = checksum
        save_json(manifest_path, manifest)
    print(dict(flags))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
