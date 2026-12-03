"""Validate the two original NCHS county classification files. Make no network requests."""

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

from probe_file_links import AGENT, EVIDENCE, FILES, JSON_SUFFIX, LIMIT
from probe_approved_files import APPROVAL, SUCCESS

DIRECTORY = Path(__file__).resolve().parent / EVIDENCE
WORKBOOK_YEAR = '2013'
CSV_YEAR = '2023'
SHEET = 'NCHSURCodes2013'
WORKBOOK_COLUMNS = ('FIPS code', 'State Abr.', 'County name', 'CBSA title', 'CBSA 2012 pop',
                    'County 2012 pop', '2013 code', '2006 code', '1990-based code')
CSV_COLUMNS = ('STFIPS', 'CTYFIPS', 'ST_ABBREV', 'CTYNAME', 'CBSATITLE', 'CBSAPOP', 'CTYPOP', 'CODE2023')
JURISDICTIONS = set('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE '
                    'NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split())
CLASS_COUNTS = {WORKBOOK_YEAR: (68, 368, 373, 358, 641, 1341), CSV_YEAR: (68, 370, 400, 356, 659, 1303)}
CELL_COLUMN = re.compile(r'([A-I])\d+')
CSV_ENCODING = 'latin-1'  # Single-byte reading for checks; the saved CSV is never re-encoded.
SPREADSHEET_XML = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def original(year):
    """Match the original response to its sidecar before parsing it."""
    path = DIRECTORY / FILES[year].rsplit('/', 1)[1]
    metadata = json.loads(Path(str(path) + JSON_SUFFIX).read_bytes())
    assert metadata['status'] == SUCCESS and metadata['method'] == 'GET' and metadata['body_saved']
    assert metadata['user_agent'] == AGENT and metadata['approval'] == APPROVAL and metadata['address'] == FILES[year]
    content = path.read_bytes()
    assert len(content) == metadata['bytes'] == int(metadata['content_length']) <= LIMIT
    assert hashlib.sha256(content).hexdigest() == metadata['sha256']
    return path


def read_workbook(path):
    """Read original cell values, including shared strings. Skip only valueless display cells."""
    with ZipFile(path) as archive:
        assert archive.testzip() is None
        workbook = ElementTree.fromstring(archive.read('xl/workbook.xml'))
        sheets = workbook.findall('.//' + SPREADSHEET_XML + 'sheet')
        assert len(sheets) == 1 and sheets[0].get('name') == SHEET
        strings = []
        for item in ElementTree.fromstring(archive.read('xl/sharedStrings.xml')):
            strings.append(''.join(item.itertext()))
        sheet = ElementTree.fromstring(archive.read('xl/worksheets/sheet1.xml'))
    result = []
    for row in sheet.findall('.//' + SPREADSHEET_XML + 'row'):
        values = {}
        for cell in row.findall(SPREADSHEET_XML + 'c'):
            value = cell.findtext(SPREADSHEET_XML + 'v')
            if value is None:
                continue
            match = CELL_COLUMN.fullmatch(cell.attrib['r'])
            assert match and match[1] not in values
            if cell.get('t') == 's':
                value = strings[int(value)]
            else:
                assert cell.get('t') in (None, 'n')
            values[match[1]] = value
        result.append(values)
    header, *records = result
    assert tuple(header.values()) == WORKBOOK_COLUMNS and len(records) == 3149
    return records


def summarize(year, states, identifiers, codes):
    """Check statewide coverage, unique native keys and the observed count of each code."""
    assert set(states) == JURISDICTIONS and len(set(identifiers)) == len(codes)
    frequencies = Counter(codes)
    assert set(frequencies) == set('123456')
    assert tuple(frequencies[code] for code in '123456') == CLASS_COUNTS[year]
    print(year, len(codes), 'distinct county identifiers;', len(JURISDICTIONS), 'jurisdictions;', sorted(frequencies.items()))


def main():
    """Check dimensions, identifiers, class distributions, markers and Connecticut geography."""
    older = read_workbook(original(WORKBOOK_YEAR))
    assert all(re.fullmatch(r'[0-9]{4,5}', row['A']) for row in older)
    summarize(WORKBOOK_YEAR, [row['B'] for row in older], [row['A'] for row in older], [row['G'] for row in older])
    assert set(row['H'] for row in older) == set('123456')
    assert set(row['I'] for row in older) == set('123456.') and sum(row['I'] == '.' for row in older) == 6
    assert sum('D' not in row for row in older) == sum(row['E'] == '.' for row in older) == 1341
    assert sum(row['F'] == '.' for row in older) == 4
    assert sum(row['B'] == 'CT' for row in older) == 8
    with original(CSV_YEAR).open(newline='', encoding=CSV_ENCODING) as handle:
        reader = csv.DictReader(handle, strict=True)
        assert tuple(reader.fieldnames) == CSV_COLUMNS
        current = list(reader)
    assert len(current) == 3156 and all(len(row) == len(CSV_COLUMNS) and None not in row.values() for row in current)
    identifiers = []
    for row in current:
        assert re.fullmatch(r'[0-9]{1,2}', row['STFIPS']) and re.fullmatch(r'[0-9]{1,3}', row['CTYFIPS'])
        identifiers.append((row['STFIPS'], row['CTYFIPS']))
    summarize(CSV_YEAR, [row['ST_ABBREV'] for row in current], identifiers, [row['CODE2023'] for row in current])
    empty_counts = []
    for column in CSV_COLUMNS:
        empty_counts.append(sum(row[column] == '' for row in current))
    assert empty_counts == [0, 0, 0, 0, 1303, 1312, 12, 0]
    connecticut = [row['CTYNAME'] for row in current if row['ST_ABBREV'] == 'CT']
    assert len(connecticut) == 17
    assert sum(name.endswith(' County') for name in connecticut) == 8
    assert sum(name.endswith(' Planning Region') for name in connecticut) == 9
    print('Earlier-edition columns, population markers, and Connecticut county and planning-region counts verified.')


if __name__ == '__main__':
    main()
