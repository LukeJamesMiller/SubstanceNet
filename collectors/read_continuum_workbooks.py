"""Read the two test workbooks without writing or converting their observations.

Executed with Python 3.12.3 and Ubuntu libfreexl1 2.0.0-1build2.
"""

import ctypes
import os
import re
from xml.etree import ElementTree
from zipfile import ZipFile

LIBRARY = 'libfreexl.so.1'
SHEET_COUNT = 32010
XLSX_NAMESPACE = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
FIPS_PATTERN = re.compile(r'[0-9]{5}\Z')
COLUMN_PATTERN = re.compile(r'[A-Z]+')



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


def read_xls(path):
    """Read the cells of the 2013 binary workbook with FreeXL."""
    reader = ctypes.CDLL(LIBRARY)
    handle = ctypes.c_void_p()
    checked(reader.freexl_open, os.fsencode(path), ctypes.byref(handle))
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


def read_xlsx(path):
    """Read XLSX zip integrity, workbook titles, shared strings and sheet cells."""
    with ZipFile(path) as workbook:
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
