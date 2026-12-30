"""Read the published text-only ACS BIFF templates with system FreeXL 2.0.0."""
import ctypes as c
import os

LIBRARY = 'libfreexl.so.1'
VERSION = b'2.0.0'
NULL = 101
TEXT_TYPES = {104, 105}


class CellPayload(c.Union):
    """Match the FreeXL_CellValue union ABI."""
    _fields_ = [('integer', c.c_int), ('number', c.c_double), ('text', c.c_char_p)]


class CellValue(c.Structure):
    """Match the FreeXL_CellValue struct ABI."""
    _fields_ = [('kind', c.c_ubyte), ('payload', CellPayload)]


class WorkbookReader:
    """Read exact text labels and preserve true workbook blanks as nulls."""

    def __init__(self):
        """Load the pinned interface and declare the foreign calls."""
        library = c.CDLL(LIBRARY)
        library.freexl_version.restype = c.c_char_p
        assert library.freexl_version() == VERSION
        signatures = {
            'open': (c.c_char_p, c.POINTER(c.c_void_p)),
            'close': (c.c_void_p,),
            'get_worksheets_count': (c.c_void_p, c.POINTER(c.c_ushort)),
            'get_worksheet_name': (c.c_void_p, c.c_ushort, c.POINTER(c.c_char_p)),
            'select_active_worksheet': (c.c_void_p, c.c_ushort),
            'worksheet_dimensions': (c.c_void_p, c.POINTER(c.c_uint), c.POINTER(c.c_ushort)),
            'get_cell_value': (c.c_void_p, c.c_uint, c.c_ushort, c.POINTER(CellValue)),
        }
        for name, arguments in signatures.items():
            function = getattr(library, 'freexl_' + name)
            function.argtypes = arguments
            function.restype = c.c_int
            setattr(self, name, function)

    def checked(self, name, *arguments):
        """Fail without substituting values if the XLS decoder rejects a call."""
        status = getattr(self, name)(*arguments)
        if status:
            raise ValueError(f'FreeXL {name} failed ({status})')

    def read_sheets(self, path):
        """Read all cells, retaining their original worksheet row and column order."""
        handle = c.c_void_p()
        try:
            self.checked('open', os.fsencode(path), c.byref(handle))
            sheets = c.c_ushort()
            self.checked('get_worksheets_count', handle, c.byref(sheets))
            assert 0 < sheets.value <= 8, (path, sheets.value)
            workbook = []
            for sheet_number in range(sheets.value):
                sheet_name = c.c_char_p()
                self.checked('get_worksheet_name', handle, sheet_number, c.byref(sheet_name))
                self.checked('select_active_worksheet', handle, sheet_number)
                height = c.c_uint()
                width = c.c_ushort()
                self.checked('worksheet_dimensions', handle, c.byref(height), c.byref(width))
                grid = []
                for row_number in range(height.value):
                    row = []
                    for position in range(width.value):
                        cell = CellValue()
                        self.checked('get_cell_value', handle, row_number, position, c.byref(cell))
                        if cell.kind == NULL:
                            row.append(None)
                        else:
                            assert cell.kind in TEXT_TYPES, (path, row_number, position, cell.kind)
                            row.append(cell.payload.text.decode('utf-8'))
                    grid.append(row)
                workbook.append(dict(name=sheet_name.value.decode('utf-8'), rows=grid))
            return workbook
        finally:
            if handle:
                self.checked('close', handle)
