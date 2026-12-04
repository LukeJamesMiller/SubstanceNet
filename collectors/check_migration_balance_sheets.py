"""Check the published migration direction, uncertainty headings and first pair on every sheet."""
import argparse
import json
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from acs_migration import MANIFEST, ROW, SNAPSHOTS, YEARS, digest, save_json, screen

OUTPUT = 'net-gross-worksheet-sample-check.json'
HEADINGS = {'I': 'Flow from Geography B to Geography A',
            'K': 'Counterflow from Geography A to Geography B',
            'M': 'Net Migration from Geography B to Geography A',
            'O': 'Gross Migration between Geography A and Geography B'}
MEASURES = 'IJKLMNOP'


def check_sheet(stream, strings):
    """Read only the two header rows and the first data row. Do not infer a missing margin."""
    for _, element in ElementTree.iterparse(stream):
        if not element.tag.endswith('}row'):
            continue
        fields = {}
        for cell in element:
            value = cell.find('{*}v')
            if value is not None:
                column = cell.attrib['r'].rstrip('0123456789')
                fields[column] = strings[int(value.text)] if cell.get('t') == 's' else value.text
        position = int(element.attrib['r'])
        if position == 2:
            for column, heading in HEADINGS.items():
                assert fields[column].rstrip('0123456789').strip() == heading, fields[column]
        if position == 3:
            assert [fields[column] for column in MEASURES] == ['Estimate','MOE'] * 4
        if position == 4:
            for column in 'ABCD':
                assert re.fullmatch(r'[0-9]{3}',fields[column])
            for column in MEASURES:
                if fields.get(column):
                    assert re.fullmatch(r'-?[0-9]+',fields[column]), fields[column]
            return [column for column in MEASURES if not fields.get(column)]
    raise ValueError('No migration record on worksheet')


def check(label):
    """Record the workbook hash and any blank sample measure positions for each jurisdiction."""
    directory = SNAPSHOTS/label/ROW
    manifest = json.loads((directory/MANIFEST).read_text())
    profiles = {}
    for year in YEARS:
        path = directory/f'county-to-county-{year-4}-{year}-ins-outs-nets-gross.xlsx'
        checksum = digest(path.read_bytes())
        assert checksum == manifest['files'][path.name]
        with ZipFile(path) as archive:
            strings = [''.join(item.itertext()) for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml'))]
            sheets = ElementTree.fromstring(archive.read('xl/workbook.xml')).findall('.//{*}sheet')
            assert len(sheets) == len({sheet.attrib['name'] for sheet in sheets}) == 52
            samples = {}
            for number, sheet in enumerate(sheets,1):
                with archive.open(f'xl/worksheets/sheet{number}.xml') as stream:
                    samples[sheet.attrib['name']] = check_sheet(stream, strings)
            profiles[path.name] = dict(sha256=checksum, blank_sample_columns_by_sheet=samples)
    save_json(directory/OUTPUT,profiles)
    payload = (directory/OUTPUT).read_bytes()
    screen(payload)
    manifest['files'][OUTPUT] = digest(payload)
    save_json(directory/MANIFEST,manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    check(parser.parse_args().snapshot)
