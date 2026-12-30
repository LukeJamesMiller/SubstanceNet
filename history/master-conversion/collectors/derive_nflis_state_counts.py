"""Reconstruct Table 2 state-count CSVs from long observations and their original layouts."""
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

TABLE = 'state-counts-table-2.csv.gz'
LAYOUT = 'state-counts-layout.json'
COUNT = re.compile(r'\d+|\d{1,3}(?:,\d{3})+')
EXTRA = ('archive', 'record', 'column')


def read_counts(path):
    """Parse the CSV as records rather than lines: state headings contain embedded newlines."""
    with ZipFile(path) as archive:
        member, = [name for name in archive.namelist() if name.lower().endswith('table2.csv')]
        body = archive.read(member)
    return list(csv.reader(io.StringIO(body.decode('cp1252'), newline='')))


def derive(label):
    """Retain original drug and state labels within each panel; do not link by row position."""
    directory = SNAPSHOTS/label/ROW
    assert not (directory/TABLE).exists()
    manifest = json.loads((directory/'manifest.json').read_text())
    layouts, dictionary, input_hashes, observations = {}, {}, {}, Counter()
    with (directory/TABLE).open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as compressed:
        with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(LONG_HEADER+EXTRA)
            for path in sorted(directory.glob('*.zip')):
                year = path.name[:4]
                if year == '2022':
                    continue  # Separate XLSX reader needed; not claimed in this table.
                rows = read_counts(path)
                input_hashes[path.name] = digest(path.read_bytes())
                assert input_hashes[path.name] == manifest['files'][path.name]
                release = json.loads((directory/(path.name+'.sidecar.json')).read_text())['release']
                headers = [index for index, row in enumerate(rows) if row and row[0].strip() == 'Drug']
                assert len(headers) == 4
                stride = headers[1]-headers[0]
                assert headers == list(range(headers[0], headers[0]+4*stride, stride))
                definition, = [row[0] for row in rows[:headers[0]] if row and 'submitted to laboratories' in row[0]]
                states = set()
                for header in headers:
                    for column, state in enumerate(rows[header][1:], start=1):
                        if not state.strip():
                            continue
                        assert state not in states
                        states.add(state)
                        for position in range(header+1, header+stride):
                            drug, value = rows[position][0], rows[position][column]
                            assert drug.strip() and COUNT.fullmatch(value), (path.name, position, column)
                            writer.writerow(('state', state, 'not stated', year+'-01-01', year+'-12-31', drug, value,
                                             value.replace(',', ''), 'observed', release, path.name, position, column))
                            descriptions = dictionary.setdefault(drug, dict(source_name=drug, unit='reports', definition_by_release={}))
                            descriptions['definition_by_release'][year] = definition
                            rows[position][column] = None
                            observations[year] += 1
                assert len(states) == 51
                layouts[path.name] = rows
    save_json(directory/LAYOUT, layouts)
    save_json(directory/'variables-table-2.json', dictionary)
    # Rebuild using only serialized derived artifacts; check each parsed record including notes and padding.
    rebuilt = json.loads((directory/LAYOUT).read_text())
    with gzip.open(directory/TABLE, 'rt', encoding='utf-8', newline='') as stream:
        for cell in csv.DictReader(stream):
            row = rebuilt[cell['archive']][int(cell['record'])]
            column = int(cell['column'])
            assert row[column] is None and cell['variable'] in dictionary and cell['geo_code']
            row[column] = cell['value_as_published']
    for name, rows in rebuilt.items():
        assert rows == read_counts(directory/name)
    save_json(directory/'issues-table-2.json', dict(inputs=input_hashes, observations=observations,
              flags={'observed':sum(observations.values()), 'suppressed_by_source':0},
              note='Only state Table 2 CSVs. No observed count cell has a suppression marker. Preserve differences in raw drug labels across panels. States are not counties.'))
    for name in (TABLE, LAYOUT, 'variables-table-2.json', 'issues-table-2.json'):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/'manifest.json', manifest)
    print(len(input_hashes), 'reconstructed tables;', sum(observations.values()), 'state counts;', len(dictionary), 'distinct labels')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
