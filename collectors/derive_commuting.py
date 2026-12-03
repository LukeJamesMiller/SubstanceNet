"""Reshape each published Census commuting flow worksheet without merging editions or sorts."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from xml.etree import ElementTree
from zipfile import ZipFile

from acs_commuting import ROW
from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
SHEET = 'xl/worksheets/sheet1.xml'
# Column letters preserve even the irregular original headings and their order.
# Schema: columns, workplace state and county columns, worker and margin columns.
SCHEMAS = {'2010': ('ABCDEFGHIJ', 'CD', 'EF'), '2013': ('ABCDEFGHIJKLMN', 'GH', 'MN'),
           '2013_table2': ('ABCDEFGHIJKLMNO', 'GH', 'NO'),
           '2015': ('ABCDEFGHIJ', 'EF', 'IJ'), '2020': ('ABCDEFGHIJ', 'EF', 'IJ')}
VARIABLES = ('workers', 'margin_of_error')
FLAGS = ('observed', 'margin_reported')
MANIFEST = 'manifest.json'
ISSUES = 'flow-issues.json'
LAYOUT = 'flow-layouts.json'
DICTIONARY = 'flow-variables.json'
INTERVAL = 30000


def worksheet(path, columns):
    """Yield original row positions and all cell texts; do not parse text codes as numbers."""
    with ZipFile(path) as archive:
        strings = []
        for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml')):
            strings.append(''.join(node.text or '' for node in item.iter(NS+'t')))
        with archive.open(SHEET) as stream:
            for event, element in ElementTree.iterparse(stream):
                if element.tag != NS+'row':
                    continue
                fields = dict.fromkeys(columns, '')
                for cell in element:
                    assert cell.find(NS+'f') is None
                    raw = cell.findtext(NS+'v')
                    if raw is None:
                        assert cell.find(NS+'is') is None
                        continue
                    column = cell.attrib['r'].rstrip('0123456789')
                    assert column in columns and cell.get('t') in (None, 'n', 's')
                    fields[column] = strings[int(raw)] if cell.get('t') == 's' else raw
                yield int(element.attrib['r']), fields
                element.clear()


def process(path, staging, sidecar):
    """Build two long observations per flow and independently rebuild the original rows."""
    columns, destination, measures = SCHEMAS.get(path.stem, SCHEMAS[path.name[:4]])
    descriptors = [column for column in columns if column not in measures]
    output = staging / (path.stem+'.csv.gz')
    header = list(LONG_HEADER) + ['worksheet_row'] + descriptors
    layout = {}
    counts = Counter()
    rows = []
    start = time.monotonic()
    with output.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=2) as compressed:
        with io.TextIOWrapper(compressed, encoding='utf-8', newline='') as text:
            writer = csv.writer(text)
            writer.writerow(header)
            for position, cells in worksheet(path, columns):
                if not cells['A'].isdigit():
                    assert not cells['B'].isdigit(), (path, position)
                    layout[str(position)] = cells
                    continue
                home = cells['A'] + cells['B']
                work_state, work_county = [cells[column] for column in destination]
                assert len(home) == 5 and home.isdigit()
                # Some destination areas have no published numerical identifier.
                # Keep the raw destination label, not a fabricated county code.
                kind = 'county_pair' if work_county.isdigit() and work_county != '000' else 'county_to_workplace_area'
                key = home + '_' + work_state + work_county
                counts[kind] += 1
                values = [cells[column] for column in descriptors]
                for variable, column, flag in zip(VARIABLES, measures, FLAGS, strict=True):
                    cell = cells[column]
                    assert cell.isascii() and cell.isdigit(), (path.name, position, column, cell)
                    writer.writerow([kind, key, 'not stated', sidecar['coverage_start'], sidecar['coverage_end'],
                                variable, cell, cell, flag, sidecar['release'], position] + values)
                rows.append((position, tuple(cells.values())))
                if position % INTERVAL == 0:
                    print(path.name, position, round(time.monotonic()-start, 1), flush=True)
    # Restore each data cell from the long table and compare to the original in order.
    with gzip.open(output, 'rt', newline='', encoding='utf-8') as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == header
        for position, cells in rows:
            rebuilt = {}
            for variable, column, flag in zip(VARIABLES, measures, FLAGS, strict=True):
                record = next(reader)
                assert record['worksheet_row'] == str(position)
                assert record['variable'] == variable and record['value_flag'] == flag
                assert record['value'] == record['value_as_published']
                rebuilt[column] = record['value_as_published']
                if variable == VARIABLES[0]:
                    first = record
                    rebuilt.update({field: record[field] for field in descriptors})
                else:
                    assert record['worksheet_row'] == first['worksheet_row']
                    assert all(record[field] == rebuilt[field] for field in descriptors)
            assert tuple(rebuilt[column] for column in columns) == cells
        assert next(reader, None) is None
    return layout, counts, [cells for position, cells in rows]


def derive(label):
    """Register verified products and compare whole parsed flow records across the paired sorts."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / MANIFEST).read_text())
    profiles = json.loads((directory / 'workbook-profile.json').read_text())
    layouts, issues, comparisons = {}, {}, {}
    with TemporaryDirectory() as temporary:
        staging = Path(temporary)
        for path in sorted(directory.glob('*.xlsx')):
            sidecar = json.loads(Path(str(path)+'.sidecar.json').read_text())
            checksum = digest(path.read_bytes())
            assert checksum == manifest['files'][path.name] == sidecar['sha256']
            notes, counts, records = process(path, staging, sidecar)
            assert sum(counts.values()) + len(notes) == profiles[path.name]['xml_rows']
            layouts[path.name] = dict(input_sha256=checksum, nondata_rows=notes,
                schema=SCHEMAS.get(path.stem, SCHEMAS[path.name[:4]]))
            issues[path.name] = dict(counts, published_rows=len(records), suppression_markers=0)
            if path.name[:4] != '2013':
                if path.stem.endswith('1'):
                    reference = Counter(records)
                else:
                    other = Counter(records)
                    comparisons[path.name[:4]] = dict(only_in_residence_sort=(reference-other).total(),
                                                       only_in_workplace_sort=(other-reference).total())
                    del reference, other
            del records
        save_json(staging / LAYOUT, layouts)
        save_json(staging / ISSUES, dict(worksheets=issues, sort_comparisons=comparisons,
            notes='Workplace state codes are not uniformly two characters. No raw code has been padded or stripped. '
                  'The 2006–2010 workbook uses 000 for non-county workplaces. Later workbooks leave county codes blank. All source names and codes are retained. Boundary vintages are not uniformly stated. '
                  'The latest workbook uses Connecticut planning regions despite the 2020 survey endpoint. '
                  'Windows are pooled. The travel-mode table omits flows with fewer than three unweighted cases '
                  'and omits empty travel modes; absent rows are not measured zeros or suppression-marker cells.'))
        save_json(staging / DICTIONARY, [dict(variable='workers', source_name='Workers in Commuting Flow (Number in 2006–2010)',
            definition='Workers in Commuting Flow', unit='workers', notes='See each workbook layout for its universe and headings.'),
            dict(variable='margin_of_error', source_name='Margin of Error (MOE in 2006–2010)', definition='Margin of Error', unit='workers',
                 notes='Reported separately for each published flow estimate.')])
        for path in staging.iterdir():
            target = directory / path.name
            checksum = digest(path.read_bytes())
            if target.exists():
                assert digest(target.read_bytes()) == checksum
            else:
                path.rename(target)
            manifest['files'][target.name] = checksum
        save_json(directory / MANIFEST, manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
