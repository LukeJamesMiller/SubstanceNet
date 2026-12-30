"""Preserve the seven columns of every annual Census estimates geography workbook."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree
from zipfile import ZipFile

from census_gazetteer import SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER

COLUMNS = 'ABCDEFG'
WIDTHS = (3, 2, 3, 5, 5, 5)
# Positions in the original row composing the identifier within its native level.
LEVELS = {'010': ('nation', (0,)), '040': ('state', (1,)), '050': ('county', (1, 2)),
          '061': ('county subdivision', (1, 2, 3)), '162': ('place', (1, 4)),
          '170': ('consolidated city', (1, 5))}
NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
SHEET = 'xl/worksheets/sheet1.xml'
PATTERN = 'all-geocodes-v*.xlsx'
MANIFEST = 'manifest.json'
TABLE_TEMPLATE = 'annual-geographies-{year}.csv.gz'
LAYOUTS = 'annual-geographies-layouts.json'
ISSUES = 'annual-geographies-issues.json'
DICTIONARY = 'annual-geographies-variables.json'
HEADER = LONG_HEADER + ('worksheet_row',)


def read_workbook(path):
    """Decode shared strings and unpadded numeric cells without guessing a display mask."""
    notes, records, blank_rows, headings = [], [], [], []
    numeric = Counter()
    with ZipFile(path) as archive:
        sheets = ElementTree.fromstring(archive.read('xl/workbook.xml')).find(NAMESPACE+'sheets')
        assert len(sheets) == 1 and archive.namelist().count(SHEET) == 1
        strings = []
        for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml')):
            strings.append(''.join(node.text or '' for node in item.iter(NAMESPACE+'t')))
        formats = ElementTree.fromstring(archive.read('xl/styles.xml')).find(NAMESPACE+'cellXfs')
        with archive.open(SHEET) as stream:
            for _, row in ElementTree.iterparse(stream):
                if row.tag != NAMESPACE+'row':
                    continue
                number = int(row.attrib['r'])
                fields = [''] * len(COLUMNS)
                for cell in row:
                    assert cell.find(NAMESPACE+'f') is None
                    raw = cell.findtext(NAMESPACE+'v')
                    if raw is None:
                        assert cell.get('t') in (None, 'n')
                        continue
                    column = cell.attrib['r'].rstrip('0123456789')
                    index = COLUMNS.index(column)
                    if cell.get('t') == 's':
                        fields[index] = strings[int(raw)]
                    else:
                        style = formats[int(cell.get('s', '0'))]
                        assert cell.get('t') in (None, 'n') and style.get('numFmtId') in ('0', '49')
                        assert raw.isascii() and raw.isdigit()
                        fields[index] = raw
                        numeric[column] += 1
                if not any(fields):
                    blank_rows.append(number)
                elif not headings and fields[0] != 'Summary Level':
                    assert not any(fields[1:])
                    notes.append([number, fields[0]])
                elif not headings:
                    assert all(fields) and len(set(fields)) == len(COLUMNS)
                    headings = fields
                    heading_row = number
                else:
                    assert fields[0] in LEVELS and fields[-1]
                    for code, width in zip(fields[:-1], WIDTHS, strict=True):
                        assert code.isascii() and code.isdigit() and len(code) == width
                    records.append((number, fields))
                row.clear()
    assert len(records) > 43000 and len(notes) == 3
    layout = dict(notes=notes, headers=headings, header_row=heading_row, blank_rows=blank_rows,
                  sheet=sheets[0].attrib['name'], native_numeric_cells_by_column=numeric)
    return layout, records


def native_key(fields):
    """Keep native levels distinct. The national row uses its published summary level."""
    kind, positions = LEVELS[fields[0]]
    return kind, ''.join(fields[position] for position in positions)


def reshape(path, year, layout, records):
    """Write a deterministic long table, then rebuild every source observation in order."""
    groups = Counter()
    with path.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0, compresslevel=3) as zipped:
        with io.TextIOWrapper(zipped, encoding='utf-8', newline='') as text:
            writer = csv.writer(text)
            writer.writerow(HEADER)
            for number, fields in records:
                kind, code = native_key(fields)
                groups[kind] += 1
                for variable, cell in zip(layout['headers'], fields, strict=True):
                    writer.writerow((kind, code, year, year+'-01-01', year+'-12-31', variable,
                                     cell, '', 'observed', year, number))
    with gzip.open(path, 'rt', encoding='utf-8', newline='') as text:
        reader = csv.reader(text)
        assert tuple(next(reader)) == HEADER
        for number, fields in records:
            kind, code = native_key(fields)
            rebuilt = []
            for variable in layout['headers']:
                row = next(reader)
                assert row[:3] == [kind, code, year] and row[5] == variable
                assert row[7:] == ['', 'observed', year, str(number)]
                rebuilt.append(row[6])
            assert rebuilt == fields
        assert next(reader, None) is None
    return groups


def derive(label):
    """Check the original hashes and add only verified products to the source manifest."""
    directory = SNAPSHOTS / label / 'row_01'
    manifest = json.loads((directory / MANIFEST).read_text())
    layouts, variables, counts = {}, {}, {}
    with TemporaryDirectory(dir=directory.parent.parent) as temporary:
        staging = Path(temporary)
        workbooks = sorted(directory.glob(PATTERN))
        assert len(workbooks) == int(manifest['end_month'][:4]) - 2015 + 1
        for workbook in workbooks:
            checksum = digest(workbook.read_bytes())
            assert manifest['files'][workbook.name] == checksum
            sidecar = json.loads(Path(str(workbook)+'.sidecar.json').read_text())
            assert checksum == sidecar['sha256']
            year = sidecar['release']
            layout, records = read_workbook(workbook)
            assert layout['notes'][0][1].endswith(year)
            table = TABLE_TEMPLATE.format(year=year)
            counts[year] = reshape(staging / table, year, layout, records)
            layouts[table] = dict(layout, input=workbook.name, sha256=checksum)
            for variable in layout['headers']:
                variables[variable] = dict(variable=variable, source_name=variable, definition=variable,
                                           unit='text', notes='Source column heading. Identifier or label; not a magnitude.')
            print(year, len(records), counts[year], flush=True)
        save_json(staging / LAYOUTS, layouts)
        save_json(staging / DICTIONARY, list(variables.values()))
        save_json(staging / ISSUES, dict(geographic_rows_by_vintage=counts, suppression_markers=0,
                  empty_observation_cells=0, source='U.S. Census Bureau, Population Division',
                  notes='Years label geographic vintages, not effective dates. Worksheets mix six native levels. '
                        'The original headings change in Vintage 2022. Layouts retain them and the original release notes. '
                        'Numeric code cells have General or Text format. No zero-padding or numeric conversion was applied.'))
        for path in staging.iterdir():
            checksum = digest(path.read_bytes())
            target = directory / path.name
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
