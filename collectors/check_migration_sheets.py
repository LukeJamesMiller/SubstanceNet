"""Check the workbook sheet inventory and one published migration flow on each sheet."""
import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from acs_migration import MANIFEST, ROW, SNAPSHOTS, workbook_inventory, digest, save_json

OUTPUT = 'worksheet-sample-check.json'
FLOW = 'Movers in County-to-County Flow'


def read_sample(stream, strings, characteristic):
    """Read the grouped headings and first data row without assuming fixed measure columns."""
    rows = {}
    for _, element in ElementTree.iterparse(stream):
        if not element.tag.endswith('}row'):
            continue
        position = int(element.attrib['r'])
        fields = {}
        for cell in element:
            value = cell.find('{*}v')
            if value is not None:
                text = strings[int(value.text)] if cell.get('t') == 's' else value.text
                fields[re.sub(r'\d+$', '', cell.attrib['r'])] = text
        rows[position] = fields
        if position == 5:
            break
    flow_column, = [column for column,title in rows[2].items() if title.strip().rstrip('0123456789') == FLOW]
    columns = list(rows[4])
    margin = columns[columns.index(flow_column)+1]
    assert rows[4][flow_column] == 'Estimate' and rows[4][margin] == 'MOE'
    for column in ('A','B','C','D'):
        assert re.fullmatch(r'[0-9]{3}',rows[5][column])
    measure = rows[5].get(flow_column, '')
    uncertainty = rows[5].get(margin, '')
    assert (not measure or measure.isdigit()) and (not uncertainty or uncertainty.isdigit())
    if characteristic:
        assert 'Code' in rows[2]['E'] and re.fullmatch(r'[0-9]{2}', rows[5]['E'])
    return dict(estimate_column=flow_column, margin_column=margin,
                first_estimate_blank=not measure, first_margin_blank=not uncertainty)


def check(label, characteristics):
    """Validate all 52 jurisdiction tabs per edition; do not infer a complete flow count."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    profiles = {}
    for year, address in workbook_inventory():
        path = directory/Path(address).name
        if not path.name.endswith('previous-residence-sort.xlsx'):
            continue
        if ('-by-' in path.name) != characteristics:
            continue
        assert digest(path.read_bytes()) == manifest['files'][path.name]
        with ZipFile(path) as archive:
            strings = [''.join(item.itertext()) for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))]
            sheets = ElementTree.fromstring(archive.read('xl/workbook.xml')).findall('.//{*}sheet')
            assert len(sheets) == 52 and len({sheet.get('name') for sheet in sheets}) == 52
            profiles[path.name] = dict(sha256=manifest['files'][path.name], sheet_flow_and_margin_columns={})
            for number,sheet in enumerate(sheets,1):
                with archive.open(f'xl/worksheets/sheet{number}.xml') as stream:
                    profiles[path.name]['sheet_flow_and_margin_columns'][sheet.attrib['name']] = read_sample(stream, strings, characteristics)
    output = 'characteristic-'+OUTPUT if characteristics else OUTPUT
    save_json(directory/output,profiles)
    manifest['files'][output] = digest((directory/output).read_bytes())
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    parser.add_argument('--characteristics', action='store_true')
    arguments = parser.parse_args()
    check(arguments.snapshot, arguments.characteristics)
