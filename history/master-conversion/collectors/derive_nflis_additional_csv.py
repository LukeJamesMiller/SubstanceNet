"""Extract the national estimates and three substance-specific state tables from NFLIS CSVs."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re
from zipfile import ZipFile

from dea_nflis import ROW, SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER

TABLE = 'additional-csv-tables.csv.gz'
LAYOUT = 'additional-csv-layout.json.gz'
DICTIONARY = 'variables-additional-csv.json'
ISSUES = 'issues-additional-csv.json'
MEMBER = re.compile(r'Table([1345])\.csv$', re.I)
NUMBER = re.compile(r'\d+(?:,\d{3})*(?:\.\d+)?')
STATE_EXCEPTIONS = {('2013', '3'): 48, ('2013', '4'): 50, ('2014', '3'): 50}
EXTRA = ('archive', 'member', 'record', 'column')


def compressed_stream(directory, name):
    """Write a gzip without timestamps or a path-dependent header."""
    return gzip.GzipFile(filename=str(directory/name), mode='wb', mtime=0)


def read_table(archive, member):
    """Read every CSV cell, including terminal padding and embedded newlines."""
    return list(csv.reader(io.StringIO(archive.read(member).decode('cp1252'), newline='')))


def extract(rows, number, expected_states):
    """Follow changes of panel heading even when a page repeats or divides a state group."""
    states = set()
    national = number == '1'
    headers = {}
    for position, row in enumerate(rows):
        if not any(cell.strip() for cell in row[1:]):
            continue  # Titles, notes and empty page separators remain in the layout.
        if row[0].strip() in ('Drug', 'State'):
            headers = {index: cell for index, cell in enumerate(row) if index and cell.strip()}
            if national:
                assert list(headers.values()) == ['Number', 'Percent']
            else:
                states.update(cell.strip() for cell in headers.values())
            continue
        assert headers and row[0].strip()
        assert all(not cell.strip() for index, cell in enumerate(row) if index and index not in headers)
        for column, heading in headers.items():
            raw = row[column]
            numeric = raw.strip().removesuffix('%')
            if raw.strip() == '*':
                assert national and any(note[0].startswith('*') for note in rows)
                flag, numeric = 'suppressed_by_source', ''
            elif raw.strip() in ('', 'No data'):
                flag, numeric = 'missing_in_source', ''
            else:
                assert NUMBER.fullmatch(numeric), (position, column, raw)
                assert raw.endswith('%') == (national and heading == 'Percent')
                numeric = numeric.replace(',', '')
                flag = 'modeled_by_source' if national else 'observed'
            unit = 'percent' if national and heading == 'Percent' else 'reports'
            variable = f'Table {number}: {row[0]}: {heading if national else "count"}'
            geography = ('nation', 'United States') if national else ('state', heading)
            yield position, column, geography, variable, row[0], raw, numeric, unit, flag
    assert national or len(states) == expected_states, (number, len(states))


def derive(label):
    """Write the four table families, then rebuild and compare every parsed CSV record."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/'manifest.json').read_text())
    assert TABLE not in manifest['files']
    layouts, dictionary, inputs = {}, {}, {}
    flags, table_counts, markers = Counter(), Counter(), Counter()
    with compressed_stream(directory, TABLE) as compressed, io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(LONG_HEADER+EXTRA)
        for path in sorted(directory.glob('*.zip')):
            year = path.name[:4]
            if year == '2022':
                continue  # Workbooks are not CSVs.
            inputs[path.name] = digest(path.read_bytes())
            assert inputs[path.name] == manifest['files'][path.name]
            release = json.loads((directory/(path.name+'.sidecar.json')).read_text())['release']
            layouts[path.name] = {}
            with ZipFile(path) as archive:
                expected_tables = 3 if year == '2016' else 4
                assert sum(bool(MEMBER.search(name)) for name in archive.namelist()) == expected_tables
                for member in sorted(archive.namelist()):
                    match = MEMBER.search(member)
                    if not match:
                        continue
                    number = match.group(1)
                    rows = read_table(archive, member)
                    definition, = [row[0] for row in rows[:4] if 'submitted to laboratories' in row[0]]
                    for position, column, geography, variable, drug, raw, numeric, unit, flag in extract(rows, number, STATE_EXCEPTIONS.get((year, number), 51)):
                        writer.writerow((*geography, 'not stated', year+'-01-01', year+'-12-31', variable, raw, numeric,
                                         flag, release, path.name, member, position, column))
                        record = dictionary.setdefault(variable, dict(source_name=drug, unit=unit, definition_by_year={}))
                        record['definition_by_year'][year] = definition
                        flags[flag] += 1
                        if not numeric:
                            markers[raw] += 1
                        rows[position][column] = None
                    layouts[path.name][member] = rows
                    table_counts[number] += 1
    with compressed_stream(directory, LAYOUT) as compressed:
        compressed.write(json.dumps(layouts, ensure_ascii=False).encode('utf-8'))
    with gzip.open(directory/LAYOUT, 'rt') as stream:
        rebuilt = json.load(stream)
    with gzip.open(directory/TABLE, 'rt', newline='') as stream:
        for cell in csv.DictReader(stream):
            row = rebuilt[cell['archive']][cell['member']][int(cell['record'])]
            column = int(cell['column'])
            assert row[column] is None and cell['variable'] in dictionary and cell['geo_code']
            row[column] = cell['value_as_published']
    marker_count = 0
    for archive_name, tables in rebuilt.items():
        with ZipFile(directory/archive_name) as archive:
            for member, rows in tables.items():
                original = read_table(archive, member)
                assert rows == original
                for row in original:
                    marker_count += row.count('*')
    assert marker_count == flags['suppressed_by_source']
    save_json(directory/DICTIONARY, dictionary)
    save_json(directory/ISSUES, dict(inputs=inputs, tables=table_counts, cells_by_flag=flags, nonnumeric_cells=markers,
              notes=['National estimates are not state counts. Precision suppressions are not zeros.',
                     'Missing state counts retain the literal blank or No data. No geographic allocation was made.',
                     'Distinct state headings: 48 in 2013 Table 3; 50 in 2013 Table 4 and 2014 Table 3; 51 elsewhere.',
                     '2016 Table 5 is PDF only. The 2022 tables are workbooks. Neither is included in this CSV reader.']))
    for name in (TABLE, LAYOUT, DICTIONARY, ISSUES):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json', manifest)
    print(table_counts, flags, markers)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
