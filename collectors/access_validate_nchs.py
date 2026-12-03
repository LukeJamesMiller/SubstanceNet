"""Parse the original NCHS classification workbook (from the row 7 access validator)."""
import re
from xml.etree import ElementTree
from zipfile import ZipFile

SHEET = 'NCHSURCodes2013'
WORKBOOK_COLUMNS = ('FIPS code', 'State Abr.', 'County name', 'CBSA title', 'CBSA 2012 pop',
                    'County 2012 pop', '2013 code', '2006 code', '1990-based code')
CSV_COLUMNS = ('STFIPS', 'CTYFIPS', 'ST_ABBREV', 'CTYNAME', 'CBSATITLE', 'CBSAPOP', 'CTYPOP', 'CODE2023')
CELL_COLUMN = re.compile(r'([A-I])\d+')
CSV_ENCODING = 'latin-1'  # Single-byte reading for checks; the saved CSV is never re-encoded.
SPREADSHEET_XML = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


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
