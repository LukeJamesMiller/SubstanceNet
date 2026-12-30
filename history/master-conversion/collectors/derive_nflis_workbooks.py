"""Read the five NFLIS 2022 publication tables without recalculating Excel cells."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
import gzip
import io
import json
from xml.etree import ElementTree
from zipfile import ZipFile

from dea_nflis import ROW, SNAPSHOTS, digest, save_json
from derive_gazetteer import LONG_HEADER
from derive_nflis_additional_csv import compressed_stream
from read_continuum_workbooks import XLSX_NAMESPACE as NS

ARCHIVE = '2022 Public Data.zip'
MEMBERS = tuple(f'2022NFLISWebsiteTable{number}.xlsx' for number in range(1, 6))
TABLE = 'workbooks-2022.csv.gz'
LAYOUT = 'workbook-layouts-2022.json.gz'
DICTIONARY = 'variables-workbooks-2022.json'
ISSUES = 'issues-workbooks-2022.json'
MANIFEST = 'manifest.json'
EXTRA = ('member', 'sheet', 'address', 'cell_type', 'style_index')
START = '2022-01-01'
END = '2022-12-31'


def parse_workbook(package, member):
    """Resolve text runs and retain stored numerals, formulas and cell positions on every sheet."""
    sheets = {}
    with ZipFile(io.BytesIO(package.read(member))) as workbook:
        assert workbook.testzip() is None
        strings = []
        for entry in ElementTree.fromstring(workbook.read('xl/sharedStrings.xml')):
            strings.append(''.join(text.text or '' for text in entry.iter(NS+'t')))
        meta = ElementTree.fromstring(workbook.read('xl/workbook.xml'))
        relationships = ElementTree.fromstring(workbook.read('xl/_rels/workbook.xml.rels'))
        targets = {rel.get('Id'): rel.get('Target') for rel in relationships}
        for sheet in meta.iter(NS+'sheet'):
            relation, = [value for key, value in sheet.attrib.items() if key.endswith('}id')]
            root = ElementTree.fromstring(workbook.read('xl/'+targets[relation]))
            rows = {}
            for row in root.iter(NS+'row'):
                cells = {}
                for cell in row.iter(NS+'c'):
                    raw = cell.findtext(NS+'v')
                    formula = cell.find(NS+'f')
                    if raw is None and formula is None:
                        continue  # Formatting-only cells are not observations.
                    kind = cell.get('t', 'n')
                    if kind == 's':
                        raw = strings[int(raw)]
                    address = cell.attrib['r']
                    cells[address] = dict(text=raw, kind=kind, style=cell.get('s', '0'))
                    if formula is not None:
                        cells[address]['formula'] = ElementTree.tostring(formula, encoding='unicode')
                if cells:
                    rows[row.attrib['r']] = cells
            sheets[sheet.attrib['name']] = dict(state=sheet.get('state', 'visible'), rows=rows)
    return sheets


def write_measure_rows(sheets, member, number, writer, release, dictionary, flags):
    """Map the visible numbered table only. The hidden QC sheets remain separate from estimates."""
    visible, = [name for name, sheet in sheets.items() if sheet['state'] == 'visible']
    rows = sheets[visible]['rows']
    definition = rows['2']['A2']['text']
    assert 'submitted to laboratories' in definition
    headings = {}
    areas = set()
    for position, cells in rows.items():
        if len(cells) == 1:
            assert 'A'+position in cells
            continue  # Title, subtitle, citation or footnote.
        label = cells['A'+position]['text']
        if label == 'Drug':
            headings = {address.removesuffix(position): cell['text'] for address, cell in cells.items() if address != 'A'+position}
            areas.update(headings.values())
            continue
        assert label and len(cells) == 1+len(headings)
        for column, heading in headings.items():
            address = column+position
            cell = cells[address]
            raw = cell['text']
            assert 'formula' not in cell and cell['kind'] in ('n', 's')
            geo_type, geo_code = ('nation', 'United States') if number == 1 else ('state', heading)
            field = heading if number == 1 else 'count'
            # Excel stores most percentages as fractions. Text totals use literal percent signs.
            unit = 'reports'
            if field == 'Percent':
                unit = 'percent' if raw.rstrip().endswith('%') else 'fraction (percentage cell)'
                if raw == '*':
                    unit = 'percentage estimate (withheld)'
            variable = f'Table {number}: {label}: {field}'
            numeric = raw.strip().replace(',', '').removesuffix('%')
            if raw == '*':
                assert number == 1
                numeric, flag = '', 'suppressed_by_source'
            else:
                assert Decimal(numeric).is_finite()
                flag = 'modeled_by_source' if number == 1 else 'observed'
                assert number == 1 or raw.isdigit()
            entry = dict(source_name=label, measure=field, unit=unit, definition=definition)
            assert dictionary.setdefault(variable, entry) == entry
            writer.writerow((geo_type, geo_code, 'not stated', START, END, variable, raw, numeric, flag, release,
                             member, visible, address, cell['kind'], cell['style']))
            flags[flag] += 1
            cell['text'] = None
    assert len(areas) == (2 if number == 1 else 51)


def derive(label):
    """Serialize, reconstruct and compare every parsed worksheet before indexing the outputs."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    assert TABLE not in manifest['files']
    checksum = digest((directory/ARCHIVE).read_bytes())
    assert checksum == manifest['files'][ARCHIVE]
    release = json.loads((directory/(ARCHIVE+'.sidecar.json')).read_text())['release']
    layouts, dictionary, flags = {}, {}, Counter()
    with ZipFile(directory/ARCHIVE) as package:
        assert set(MEMBERS) == {name for name in package.namelist() if name.endswith('.xlsx')}
        with compressed_stream(directory, TABLE) as compressed, io.TextIOWrapper(compressed, encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(LONG_HEADER+EXTRA)
            for number, member in enumerate(MEMBERS, start=1):
                sheets = parse_workbook(package, member)
                write_measure_rows(sheets, member, number, writer, release, dictionary, flags)
                layouts[member] = sheets
        with compressed_stream(directory, LAYOUT) as compressed:
            compressed.write(json.dumps(layouts, ensure_ascii=False).encode())
        with gzip.open(directory/LAYOUT, 'rt') as stream:
            rebuilt = json.load(stream)
        with gzip.open(directory/TABLE, 'rt', newline='') as stream:
            for record in csv.DictReader(stream):
                address = record['address']
                position = address.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ')
                cell = rebuilt[record['member']][record['sheet']]['rows'][position][address]
                assert cell['text'] is None and record['variable'] in dictionary and record['geo_code']
                cell['text'] = record['value_as_published']
        hidden_cells, markers = 0, 0
        for member in MEMBERS:
            original = parse_workbook(package, member)
            assert rebuilt[member] == original
            for sheet in original.values():
                for row in sheet['rows'].values():
                    markers += sum(cell['text'] == '*' for cell in row.values())
                    if sheet['state'] == 'hidden':
                        hidden_cells += len(row)
        assert flags['suppressed_by_source'] == markers
    save_json(directory/DICTIONARY, dictionary)
    save_json(directory/ISSUES, dict(input_sha256={ARCHIVE:checksum}, flags=flags, hidden_cells=hidden_cells,
              notes=['Preserve Excel numeric literals. Numeric percentage cells store fractions; text percentage totals use percentage points.',
                     'Four hidden auxiliary sheets are retained in the layout, not counted as separate published observations.',
                     'National estimates differ from state counts. No state is attributed to counties.']))
    for name in (TABLE, LAYOUT, DICTIONARY, ISSUES):
        manifest['files'][name] = digest((directory/name).read_bytes())
    save_json(directory/MANIFEST, manifest)
    print(flags, hidden_cells, 'auxiliary cells;', len(dictionary), 'variables')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
