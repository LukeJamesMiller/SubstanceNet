"""Reshape and independently reconstruct the two Census SNAP model input tables."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
import re

from census_gazetteer import SNAPSHOTS, digest, save_json
from census_snap import NAMES, ROW
from derive_gazetteer import LONG_HEADER
from read_continuum_workbooks import read_xls

TABLE = 'recipients.csv.gz'
LAYOUT = 'layout.json'
DICTIONARY = 'variables.json'
ISSUES = 'issues.json'
DEFINITION = 'This file contains county estimates of the total number of SNAP benefits recipients for all states and the District of Columbia, for July of the reference year.'
FIELD = 'SNAP benefits recipients'
EXTRAS = ('file', 'row', 'column', 'state_as_published', 'county_as_published', 'name_as_published')
DASH = ' -   '


def text(value):
    """Render the parsed cell without reformatting source strings."""
    return '' if value is None else str(value)


def derive(label):
    """Keep the two representations separate, including workbook zeros and CSV dashes."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    inputs = {}
    layouts = {}
    originals = {}
    flags = {}
    numeric = {}
    for name in NAMES:
        path = directory / name
        inputs[name] = digest(path.read_bytes())
        assert inputs[name] == manifest['files'][name]
        if name.endswith('.csv'):
            with path.open(encoding='ascii', newline='') as stream:
                rows = list(csv.reader(stream))
        else:
            sheets = read_xls(path)
            assert list(sheets) == ['cntysnap']
            rows = sheets['cntysnap']
        offset = next(index for index, row in enumerate(rows) if row[0] == 'State FIPS code') + 1
        layouts[name] = rows[:offset]
        originals[name] = rows[offset:]
        flags[name] = Counter()
        numeric[name] = {}
    dictionary = {FIELD: dict(source_name='County SNAP benefits recipients', definition=DEFINITION, unit='people',
        note='July reference month. County inputs are controlled to state averages. See native heading in layout.')}
    with (directory / TABLE).open('wb') as output, gzip.GzipFile(fileobj=output, mode='wb', mtime=0) as compressed, io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow((*LONG_HEADER, *EXTRAS))
        for name in NAMES:
            release = json.loads((directory / (name + '.sidecar.json')).read_text())['release']
            header = layouts[name][-1]
            for position, row in enumerate(originals[name]):
                assert len(row) == len(header) and len(header) == 33
                state = str(int(row[0])).zfill(2)
                county = str(int(row[1])).zfill(3)
                area = state if county == '000' else state + county
                for column, cell in enumerate(row[3:], 3):
                    year = header[column][-4:]
                    assert year.isdigit()
                    raw = text(cell)
                    if raw == DASH:
                        value, flag = '', 'unexplained_dash'
                    elif raw == '':
                        value, flag = '', 'missing_in_source'
                    else:
                        digits = raw.replace(',', '')
                        assert re.fullmatch(r'\d+(\.0)?', digits), repr(raw)
                        value, flag = digits, 'observed'
                    flags[name][flag] += 1
                    key = (area, year)
                    assert key not in numeric[name]
                    numeric[name][key] = int(float(value)) if value else raw
                    writer.writerow(('state' if county == '000' else 'county', area, 'not stated', year+'-07-01',
                        year+'-07-31', FIELD, raw, value, flag, release, name, position, column, *map(text, row[:3])))
    save_json(directory / LAYOUT, dict(inputs=inputs, preambles_and_headers=layouts))
    save_json(directory / DICTIONARY, dictionary)
    # Rebuild each row in order using the identifiers and native values in the long table.
    rebuilt = {}
    for name in NAMES:
        rebuilt[name] = []
    with gzip.open(directory / TABLE, 'rt', newline='') as stream:
        for cell in csv.DictReader(stream):
            name = cell['file']
            position = int(cell['row'])
            column = int(cell['column'])
            assert cell['variable'] in dictionary and re.fullmatch(r'(\d{2}|\d{5})', cell['geo_code'])
            if column == 3:
                assert position == len(rebuilt[name])
                rebuilt[name].append([cell[key] for key in EXTRAS[-3:]])
            assert len(rebuilt[name][position]) == column
            rebuilt[name][position].append(cell['value_as_published'])
    saved_layouts = json.loads((directory / LAYOUT).read_text())['preambles_and_headers']
    for name in NAMES:
        assert layouts[name] == saved_layouts[name] and len(rebuilt[name]) == len(originals[name])
        for original, recovered in zip(originals[name], rebuilt[name], strict=True):
            assert list(map(text, original)) == recovered
    csv_name, workbook_name = NAMES
    assert numeric[csv_name].keys() == numeric[workbook_name].keys()
    differences = Counter()
    for key, csv_value in numeric[csv_name].items():
        excel_value = numeric[workbook_name][key]
        if csv_value != excel_value:
            differences[str((csv_value, excel_value))] += 1
    save_json(directory / ISSUES, dict(inputs=inputs, flags=flags, format_differences=differences,
        unexplained_dash='Literal CSV dash with surrounding spaces. No suppression rule documented. Not recoded to zero.',
        geography='State rows and county rows coexist. Boundary year not specified. No exact-vintage roster check possible.',
        time='July labels represent reference periods. Some states report nearby periods. No July 2024 or 2025 column.',
        release='CSV has a December 2022 release line and a January 2026 citation. Do not infer historical editions from the columns.'))
    for name in (TABLE, LAYOUT, DICTIONARY, ISSUES):
        manifest['files'][name] = digest((directory / name).read_bytes())
    save_json(directory / 'manifest.json', manifest)
    print('Reconstructed both tables:', flags, 'format differences:', differences)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
