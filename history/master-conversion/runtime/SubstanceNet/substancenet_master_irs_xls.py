"""BIFF8 worksheet adapter for the four pinned IRS migration archives only."""
from contextlib import contextmanager
import hashlib
import io
from pathlib import Path
import struct
import zipfile

FAMILY = 'row-57-zip-xls'
SOURCE_ROOT = 'snapshots/first-2025-12/row_57/'
# Frozen first-2025-12 row_57 manifest (6dd302787fbf6995ac15d32c2b5fc8e37192d8e3).
ARCHIVES = {
    '1617migrationdata.zip': '50d54b50165dbeef8e03dd68e0d7d0ab01ec58d94d9531bf7705a6a62d1ddd7d',
    '1718migrationdata.zip': '79971c2887dd2ffbee36715977dafe0eb653c411d72413c8bc67be9bc28dcfc9',
    '1819migrationdata.zip': 'e0629e920f5c7df3dfbe32248ac7f87f23df3da591c7134a8cb8c9b708e85053',
    '1920migrationdata.zip': '016d9c79271281d5e1d2482d1e6f2dadcdb733d1f88326f37733e7dd224bbc9f',
}


def decoder():
    from substancenet_master_data import MasterDataError
    try:
        import xlrd
    except ImportError as error:
        raise MasterDataError('Install xlrd==2.0.2 in the Parquet interpreter for frozen IRS XLS') from error
    if xlrd.__version__ != '2.0.2':
        raise MasterDataError('Frozen IRS BIFF8 workbook adapter requires xlrd==2.0.2')
    return xlrd


def validate_descriptor(descriptor):
    from substancenet_master_data import MasterDataError, _require_text

    artifact, reader = descriptor['artifact'], descriptor['reader']
    archive = Path(artifact.get('source_path') or '').name
    member = _require_text(reader, 'zip_member')
    _require_text(reader, 'sheet')
    if (descriptor['source_row'] != 57 or archive not in ARCHIVES or
            artifact.get('source_path') != SOURCE_ROOT + archive or artifact.get('sha256') != ARCHIVES[archive] or not member.lower().endswith('.xls')):
        raise MasterDataError('XLS reader requires an exact frozen row-57 IRS migration ZIP/member')
    for key, maximum in (('expected_rows', 65536), ('member_size_bytes', 32 * 1024 * 1024)):
        if type(reader.get(key)) is not int or not 0 < reader[key] <= maximum:
            raise MasterDataError(f'Invalid frozen IRS XLS reader.{key}')
    reader.setdefault('first_row', 1)
    if type(reader['first_row']) is not int or reader['first_row'] != 1:
        raise MasterDataError('Frozen IRS XLS conversion must start at worksheet row 1')
    reader.setdefault('compression', 'zstd')


def formula_records(book, index):
    """Capture original standalone FORMULA payloads alongside xlrd cached values.

    xlrd 2.0.2 intentionally exposes only the cache. Its pinned on-demand
    offsets refer to the BIFF substream in book.mem; skip nested chart streams.
    No formulas are evaluated and no tokens are reconstructed.
    """
    from substancenet_master_data import MasterDataError

    pos = book._sh_abs_posn[index]
    end = book.base + book.stream_len
    depth = 0
    formulas = {}
    while pos + 4 <= end:
        op, length = struct.unpack_from('<HH', book.mem, pos)
        start = pos + 4
        pos = start + length
        if pos > end:
            break
        if op == 0x0809:  # BOF
            depth += 1
        elif op == 0x000A:  # EOF
            depth -= 1
            if depth == 0:
                return formulas
        elif depth == 1:
            if op in {0x0206, 0x0406, 0x04BC, 0x0221, 0x0236, 0x0036, 0x0021}:
                raise MasterDataError('Unsupported grouped or non-BIFF8 formula in IRS worksheet')
            if op == 0x0006:
                if length < 22:
                    raise MasterDataError('Truncated BIFF8 FORMULA record')
                cell = struct.unpack_from('<HH', book.mem, start)
                token_len = struct.unpack_from('<H', book.mem, start + 20)[0]
                if cell in formulas or token_len > length - 22:
                    raise MasterDataError('Ambiguous BIFF8 FORMULA payload')
                # PtgExp and PtgTbl depend on shared/array/table definitions.
                if token_len and book.mem[start + 22] in (0x01, 0x02):
                    raise MasterDataError('Unsupported indirect BIFF8 formula tokens')
                formulas[cell] = bytes(book.mem[start:pos])
    raise MasterDataError('No complete BIFF8 worksheet substream')


@contextmanager
def worksheet(archive_path, reader, width):
    from substancenet_master_data import MasterDataError

    xlrd = decoder()
    if not 0 < width <= 256:
        raise MasterDataError('Invalid BIFF8 census field count')
    with zipfile.ZipFile(archive_path) as archive:
        matches = [m for m in archive.infolist() if m.filename == reader['zip_member']]
        if len(matches) != 1 or matches[0].is_dir():
            raise MasterDataError('IRS XLS archive member is missing or ambiguous')
        if matches[0].file_size != reader['member_size_bytes']:
            raise MasterDataError('IRS XLS archive member length differs from frozen census')
        # read verifies the ZIP member CRC; input SHA binds the entire archive.
        contents = archive.read(matches[0])
    book = xlrd.open_workbook(file_contents=contents, on_demand=True,
                              formatting_info=True, ragged_rows=True, logfile=io.StringIO())
    try:
        names = book.sheet_names()
        if book.biff_version != 80 or names.count(reader['sheet']) != 1:
            raise MasterDataError('Expected one exact named BIFF8 worksheet in IRS XLS member')
        index = names.index(reader['sheet'])
        formulas = formula_records(book, index)
        sheet = book.sheet_by_index(index)
        # Styling alone can extend the used ranges in xlrd. Retain explicit
        # styled blanks within the measured census rectangle, not beyond it.
        actual_rows = actual_width = 0
        for row in range(sheet.nrows):
            types = sheet.row_types(row)
            for col in range(len(types) - 1, -1, -1):
                if types[col] not in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    actual_rows = row + 1
                    actual_width = max(actual_width, col + 1)
                    break
        if ((actual_rows, actual_width) != (reader['expected_rows'], width) or
                any(r >= actual_rows or c >= width for r, c in formulas)):
            raise MasterDataError(f'IRS XLS value rectangle differs from census: {actual_rows}x{actual_width}')
        yield book, sheet, formulas
        if formulas:
            raise MasterDataError('Unconsumed BIFF8 formula cells')
    finally:
        book.release_resources()


def typed_cell(book, sheet, row, col, kind, formula):
    # xlrd's stable BIFF ctype tags map respectively to empty, text, number,
    # date serial, boolean, error code, and explicit blank. No coercion by name.
    if kind == 0:
        return None
    value = sheet.cell_value(row, col)
    xf_index = sheet.cell_xf_index(row, col)
    code = book.xf_list[xf_index].format_key
    fmt = book.format_map.get(code)
    return dict(kind=('empty', 'text', 'number', 'date_serial', 'boolean', 'error', 'blank')[kind],
                text=value if kind == 1 else None,
                number=value if kind in (2, 3) else None,
                boolean=bool(value) if kind == 4 else None,
                error_code=value if kind == 5 else None,
                xf_index=xf_index, number_format_key=code,
                number_format=fmt.format_str if fmt is not None else None,
                biff8_formula_payload=formula)


def convert(descriptor, staging):
    from substancenet_master_data import (MasterDataError, RECORD_ORDINAL_COLUMN,
        _arrow, _file_digest, _stat_identity, _verified_input_digest)

    arrow, _, parquet = _arrow()
    reader, fields = descriptor['reader'], descriptor['fields']
    path = Path(descriptor['artifact']['path'])
    digest = _verified_input_digest(descriptor, _stat_identity(path)) or _file_digest(path)
    if digest != descriptor['artifact']['sha256']:
        raise MasterDataError('Frozen IRS XLS input SHA-256 does not match')
    output = staging / 'data.parquet'
    cell_type = arrow.struct([('kind', arrow.string()), ('text', arrow.large_string()),
        ('number', arrow.float64()), ('boolean', arrow.bool_()), ('error_code', arrow.uint8()),
        ('xf_index', arrow.uint16()), ('number_format_key', arrow.uint16()),
        ('number_format', arrow.string()), ('biff8_formula_payload', arrow.binary())])
    count = 0
    with worksheet(path, reader, len(fields)) as (book, sheet, formulas):
        formula_count = len(formulas)
        schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] +
            [arrow.field(f['master_column'], cell_type) for f in fields],
            metadata={b'biff_version': b'8', b'excel_datemode': str(book.datemode).encode('ascii')})
        columns = [[] for _ in schema]
        size = 0
        with parquet.ParquetWriter(output, schema, compression=reader['compression']) as writer:
            def flush():
                if columns[0]:
                    writer.write_batch(arrow.RecordBatch.from_arrays(columns, schema=schema))
                    for column in columns:
                        column.clear()

            for row in range(reader['expected_rows']):
                types = sheet.row_types(row)
                columns[0].append(row + 1)
                for col, column in enumerate(columns[1:]):
                    formula = formulas.pop((row, col), None)
                    kind = types[col] if col < len(types) else 0
                    if formula is not None and not kind:
                        raise MasterDataError('No cached result for BIFF8 formula')
                    cell = typed_cell(book, sheet, row, col, kind, formula)
                    column.append(cell)
                    if cell is not None:
                        size += (64 + 4 * (len(cell['text'] or '') + len(cell['number_format'] or ''))
                                 + len(formula or b''))
                count += 1
                if len(columns[0]) >= reader['batch_rows'] or size >= reader['batch_bytes']:
                    flush()
                    size = 0
            flush()
    footer = parquet.ParquetFile(output)
    if footer.metadata.num_rows != count or not footer.schema_arrow.equals(schema, check_metadata=True):
        raise MasterDataError('IRS XLS Parquet footer differs from converted worksheet')
    for field in fields:
        field.update(physical_column=field['master_column'], arrow_type=str(cell_type),
                     representation='biff8_typed_cell_with_cached_value_and_original_formula_payload')
    return dict(input_sha256=digest, row_count=count, sha256=_file_digest(output),
        size=output.stat().st_size, filename=output.name, disposition='converted', portable=True,
        worksheet_member=reader['zip_member'], ordinal_runs=[[1, count]],
        physical_schema=str(schema), physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
        validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=count,
            field_count=len(fields), formula_count=formula_count,
            null_policy='absent_cell_is_null; explicit_blank_inside_census_rectangle_is_typed'))
