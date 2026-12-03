"""Read the two test workbooks without writing or converting their observations.

Executed with Python 3.12.3 and Ubuntu libfreexl1 2.0.0-1build2.
"""

from collections import Counter
import ctypes
import json
import os
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile

EVIDENCE = Path(__file__).resolve().parent / 'evidence'
LIBRARY = 'libfreexl.so.1'
SHEET_COUNT = 32010
XLS_DOCUMENT = EVIDENCE / 'xls-2013.body'
XLSX_DOCUMENT = EVIDENCE / 'xlsx-2023.body'
XLSX_NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
FIPS_PATTERN = re.compile(r'[0-9]{5}\Z')
COLUMN_PATTERN = re.compile(r'[A-Z]+')
TERRITORY_CODES = {'AS', 'GU', 'MP', 'PR', 'VI'}



class CellContent(ctypes.Union):
    """Match the FreeXL public cell value ABI."""

    _fields_ = [('integer', ctypes.c_int), ('decimal', ctypes.c_double), ('text', ctypes.c_char_p)]


class Cell(ctypes.Structure):
    """Match the FreeXL public cell container ABI."""

    _fields_ = [('kind', ctypes.c_ubyte), ('content', CellContent)]


def checked(function, *arguments):
    """Fail on every FreeXL error."""
    outcome = function(*arguments)
    assert outcome == 0, (function.__name__, outcome)


def read_xls_cell(reader, handle, row_index, column_index):
    """Read one cell, preserving native identifier strings and numeric types."""
    cell = Cell()
    checked(reader.freexl_get_cell_value, handle, ctypes.c_uint(row_index), ctypes.c_ushort(column_index), ctypes.byref(cell))
    if cell.kind == 101:
        return None
    if cell.kind == 102:
        return cell.content.integer
    if cell.kind == 103:
        return cell.content.decimal
    assert cell.kind in {104, 105, 106, 107, 108}, cell.kind
    return cell.content.text.decode('utf-8')


def read_xls():
    """Read the cells of the 2013 binary workbook with FreeXL."""
    reader = ctypes.CDLL(LIBRARY)
    handle = ctypes.c_void_p()
    checked(reader.freexl_open, os.fsencode(XLS_DOCUMENT), ctypes.byref(handle))
    sheets = {}
    try:
        sheet_count = ctypes.c_uint()
        checked(reader.freexl_get_info, handle, ctypes.c_ushort(SHEET_COUNT), ctypes.byref(sheet_count))
        for sheet_index in range(sheet_count.value):
            sheet_name = ctypes.c_char_p()
            checked(reader.freexl_get_worksheet_name, handle, ctypes.c_ushort(sheet_index), ctypes.byref(sheet_name))
            checked(reader.freexl_select_active_worksheet, handle, ctypes.c_ushort(sheet_index))
            row_count = ctypes.c_uint()
            column_count = ctypes.c_ushort()
            checked(reader.freexl_worksheet_dimensions, handle, ctypes.byref(row_count), ctypes.byref(column_count))
            rows = []
            for row_index in range(row_count.value):
                row = []
                for column_index in range(column_count.value):
                    row.append(read_xls_cell(reader, handle, row_index, column_index))
                if any(value is not None for value in row):
                    rows.append(row)
            sheets[sheet_name.value.decode('utf-8')] = rows
    finally:
        checked(reader.freexl_close, handle)
    return sheets


def read_xlsx():
    """Read XLSX zip integrity, workbook titles, shared strings and sheet cells."""
    with ZipFile(XLSX_DOCUMENT) as workbook:
        assert workbook.testzip() is None
        workbook_info = ElementTree.fromstring(workbook.read('xl/workbook.xml'))
        sheet_names = [sheet.attrib['name'] for sheet in workbook_info.findall(f'.//{XLSX_NAMESPACE}sheet')]
        assert sheet_names == ['Rural-urban Continuum Code 2023', 'Documentation'], sheet_names
        shared_strings = ElementTree.fromstring(workbook.read('xl/sharedStrings.xml'))
        strings = []
        for entry in shared_strings:
            strings.append(''.join(entry.itertext()))
        sheets = {}
        for sheet_number, sheet_name in enumerate(sheet_names, start=1):
            sheet_data = ElementTree.fromstring(workbook.read(f'xl/worksheets/sheet{sheet_number}.xml'))
            rows = []
            for xml_row in sheet_data.findall(f'.//{XLSX_NAMESPACE}row'):
                values = {}
                for cell in xml_row:
                    value = cell.findtext(f'{XLSX_NAMESPACE}v')
                    if value is None:
                        continue
                    if cell.get('t') == 's':
                        value = strings[int(value)]
                    else:
                        assert cell.get('t') in {None, 'n'}, cell.attrib
                        value = int(value)
                    column = COLUMN_PATTERN.match(cell.attrib['r']).group()
                    values[column] = value
                if values:
                    rows.append(values)
            sheets[sheet_name] = rows
        return sheets


def summarize(rows, index_column, code_column, state_column):
    """Summarize text keys and native classification markers without recoding."""
    by_fips = {}
    by_jurisdiction = Counter()
    codes = Counter()
    markers = []
    for row in rows:
        identifier = row[index_column]
        assert isinstance(identifier, str) and FIPS_PATTERN.fullmatch(identifier), row
        assert identifier not in by_fips, identifier
        code = row.get(code_column) if isinstance(row, dict) else row[code_column]
        by_fips[identifier] = code
        by_jurisdiction[row[state_column]] += 1
        if code not in range(1, 10):
            markers.append(row)
        codes[str(code)] += 1
    return by_fips, {'jurisdiction_records': dict(sorted(by_jurisdiction.items())),
                     'code_records': dict(sorted(codes.items())),
                     'rows': len(by_fips), 'unclassified': markers}


def main():
    """Inspect both editions and compare keys without constructing a geographic crosswalk."""
    sheets_2013 = read_xls()
    sheets_2023 = read_xlsx()
    assert list(sheets_2013) == ['Rural-urban Continuum Code 2013', 'Documentation']
    rows_2013 = sheets_2013['Rural-urban Continuum Code 2013']
    rows_2023 = sheets_2023['Rural-urban Continuum Code 2023']
    assert rows_2013[0] == ['FIPS', 'State', 'County_Name', 'Population_2010', 'RUCC_2013', 'Description']
    expected_2023 = {'A': 'FIPS', 'B': 'State', 'C': 'County_Name', 'D': 'Population_2020', 'E': 'RUCC_2023', 'F': 'Description'}
    assert rows_2023[0] == expected_2023
    for row in rows_2023[1:]:
        assert set(row) in (set(expected_2023), set(expected_2023) - {'E'}), row
    keys_2013, counts_2013 = summarize(rows_2013[1:], 0, 4, 1)
    keys_2023, counts_2023 = summarize(rows_2023[1:], 'A', 'E', 'B')
    shared = keys_2013.keys() & keys_2023.keys()
    assert len(keys_2013) == 3234 and len(keys_2023) == 3235
    assert len(counts_2013['jurisdiction_records']) == len(counts_2023['jurisdiction_records']) == 56
    assert all(counts_2013['jurisdiction_records'][territory] == counts_2023['jurisdiction_records'][territory]
               for territory in TERRITORY_CODES)
    assert sum(counts_2013['jurisdiction_records'][territory] for territory in TERRITORY_CODES) == 91
    assert {row[0] for row in counts_2013['unclassified']} == {'60030', '69085'}
    assert {row['A'] for row in counts_2023['unclassified']} == {'60030', '60040'}
    assert all(row[3] == 0 and row[4] is None and row[5] == 'Not Applicable '
               for row in counts_2013['unclassified'])
    assert all(row['D'] == 0 and 'E' not in row and row['F'] == 'Not Applicable'
               for row in counts_2023['unclassified'])
    assert len(shared) == 3222
    assert keys_2013['01001'] == keys_2023['01001'] == 2
    counts = {'edition_2013': counts_2013, 'edition_2023': counts_2023,
              'shared_fips': len(shared), 'only_2013': sorted(keys_2013.keys() - keys_2023.keys()),
              'only_2023': sorted(keys_2023.keys() - keys_2013.keys()),
              'shared_fips_with_two_differing_codes': sum(
                  1 for key in shared if keys_2013[key] in range(1, 10)
                  and keys_2023[key] in range(1, 10) and keys_2013[key] != keys_2023[key]
              )}
    print(json.dumps(counts, indent=2))


if __name__ == '__main__':
    main()
