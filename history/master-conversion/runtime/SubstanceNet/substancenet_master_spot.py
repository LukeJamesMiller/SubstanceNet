"""Check a loaded worker receipt before commit. Never log source values."""
from collections import Counter
import codecs
import csv
import hashlib
import io
from pathlib import Path

import substancenet_master_data as data


class _Mismatch(ValueError):
    """Only fixed diagnostic strings may leave this module."""


def _check(condition, message):
    if not condition:
        raise _Mismatch(message)


def _positions(size):
    return sorted({0, size // 2, size - 1}) if size else []


def _xls_source(receipt, reader, validation, count, width):
    """Read typed cells at original BIFF8 coordinates without using the writer."""
    limit = 2 * 1024 * 1024
    if (reader['format'] != 'native_extra' or reader.get('kind') != 'xls'
            or reader.get('zip_member') or reader.get('tar_member') or not count or not width
            or count * width > 200000 or receipt['input_stat']['size'] > limit):
        return None
    path = Path(receipt['input_path'])
    try:
        if not path.is_file() or data._stat_identity(path) != receipt['input_stat']:
            return None
        with path.open('rb') as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit or data._stat_identity(path) != receipt['input_stat']:
            return None
    except OSError:
        return None
    import xlrd
    layout = validation.get('worksheet_layout')
    first, last = 1, count
    if layout:
        first, last = layout['first_data_row'], layout['last_data_row']
        _check(1 <= first <= last <= count and last - first + 1 == layout['data_row_count'],
               'Invalid XLS data row bounds')
    rows = sorted({first, (first + last) // 2, last})
    positions = _positions(width)
    expected = {}
    with xlrd.open_workbook(file_contents=raw, on_demand=True, formatting_info=True,
                            ragged_rows=True, logfile=io.StringIO()) as book:
        _check(book.biff_version == 80 and book.sheet_names().count(reader['sheet']) == 1,
               'Local BIFF8 sheet differs')
        sheet = book.sheet_by_name(reader['sheet'])
        if sheet.nrows * sheet.ncols > 200000:
            return None
        _check(sheet.nrows >= count and sheet.ncols >= width, 'Local XLS dimensions differ')
        kinds = {xlrd.XL_CELL_TEXT: ('text', 'text'), xlrd.XL_CELL_NUMBER: ('number', 'number'),
                 xlrd.XL_CELL_DATE: ('date_serial', 'number'), xlrd.XL_CELL_BOOLEAN: ('boolean', 'boolean'),
                 xlrd.XL_CELL_ERROR: ('error', 'error_code'), xlrd.XL_CELL_BLANK: ('blank', None)}
        for row in rows:
            values = {}
            for col in positions:
                cell = sheet.cell(row - 1, col) if col < sheet.row_len(row - 1) else None
                if cell is None or cell.ctype == xlrd.XL_CELL_EMPTY:
                    values[col] = None
                else:
                    kind, key = kinds[cell.ctype]
                    value = bool(cell.value) if key == 'boolean' else cell.value
                    values[col] = dict(kind=kind, text=None, number=None, boolean=None, error_code=None)
                    if key:
                        values[col][key] = value
            expected[row] = values
    return expected


def _sample_xls(output, fields, ordinal, lookup, base, expected, counts):
    """Read only relevant row groups and columns of an eligible small workbook."""
    names = {k: fields[k]['physical_column'] for k in _positions(len(fields))}
    for group in range(output.metadata.num_row_groups):
        size = output.metadata.row_group(group).num_rows
        rows = [row for row in expected if base < row <= base + size]
        if rows:
            batch = output.read_row_group(group, columns=[ordinal, *names.values()], use_threads=False)
            batch.validate(full=True)
            _check(batch.num_rows == size, 'XLS sample row group count differs')
            for row in rows:
                index = row - base - 1
                _check(batch.column(ordinal)[index].as_py() == lookup(row - 1) == row,
                       'Sampled XLS row locator differs')
                for col, name in names.items():
                    actual, wanted = batch.column(name)[index].as_py(), expected[row][col]
                    _check((actual is None and wanted is None) or
                           (actual is not None and wanted is not None and
                            all(actual[key] == value for key, value in wanted.items())),
                           'Parquet cell differs from local XLS sample')
                    counts['source_values_checked'] += 1
            counts['groups_sampled'] += 1
            counts['rows_sampled'] += len(rows)
        base += size


def _source_prefix(receipt, reader):
    """At most three original records from an unchanged local plain-text file."""
    if (reader['format'] not in ('csv', 'tsv') or reader['header_records'] not in (0, 1)
            or any(reader.get(key) for key in ('zip_member', 'tar_member', 'input_compression',
                   'preserve_csv_token_bytes', 'preserve_empty_records', 'section_boundary'))
            or any(key.startswith('exact_csv_') for key in reader)):
        return []
    path = Path(receipt['input_path'])
    try:
        if not path.is_file() or data._stat_identity(path) != receipt['input_stat']:
            return []
        with path.open('rb') as stream:
            raw = stream.read(65536)
        if data._stat_identity(path) != receipt['input_stat']:
            return []
    except OSError:
        return []  # Temporary restored sources may already have been evicted.
    complete = len(raw) == receipt['input_stat']['size']
    text = codecs.getincrementaldecoder(reader['encoding'])().decode(raw, final=complete)
    if not complete:
        text = text[:max(text.rfind('\r'), text.rfind('\n')) + 1]
    records = csv.reader(io.StringIO(text, newline=''), strict=True, **{
        key: reader[key] for key in ('delimiter', 'quotechar', 'escapechar', 'doublequote')})
    result = []
    try:
        for index, values in enumerate(records):
            if index >= reader['header_records']:
                result.append(values)
                if len(result) == 3:
                    break
    except csv.Error:
        if complete:
            raise _Mismatch('Local CSV sample could not be parsed') from None
        # A quoted field can extend past the prefix. Keep only complete records.
    return result


def _ordinals(identity, count):
    """Map increasing output offsets to source rows, including sparse worksheets."""
    for key in ('nested_member_runs', 'flat_member_runs'):
        if key in identity:
            previous = 0
            for start, end, *_ in identity[key]:
                _check(start == previous + 1 and end >= previous, 'Invalid archive member bounds')
                previous = end
            _check(previous == count, 'Archive member counts disagree')
    if 'json_record_keys' in identity:
        _check(len(identity['json_record_keys']) == count, 'JSON record key count differs')
    runs = identity.get('ordinal_runs')
    first = identity['first_native_ordinal']
    if runs is None:
        _check(first >= 1, 'Invalid first native ordinal')
        return lambda offset: first + offset
    total = previous = 0
    for start, end in runs:
        if not count and end == start - 1:
            continue
        _check(previous < start <= end, 'Overlapping or invalid native ordinal runs')
        total += end - start + 1
        previous = end
    _check(total == count, 'Native ordinal runs disagree with table count')
    index = base = 0

    def lookup(offset):
        nonlocal index, base
        while index < len(runs):
            start, end = runs[index]
            length = end - start + 1
            if offset < base + length:
                return start + offset - base
            index += 1
            base += length
        raise _Mismatch('Sample outside native ordinal runs')

    return lookup


def _schema(schema, manifest, ordinal):
    descriptor = manifest['descriptor']
    fields = descriptor['fields']
    expected = [ordinal] if ordinal else []
    expected.extend(field['physical_column'] for field in fields)
    # Some converters also preserve a geometry or the complete XML document.
    for key in ('geometry_column', 'xml_bytes_column'):
        if key in manifest['validation']:
            expected.append(manifest['validation'][key])
    _check(schema.names == expected, 'Parquet fields or column order differ')
    _check(hashlib.sha256(schema.serialize().to_pybytes()).hexdigest()
           == manifest['physical_schema_sha256'], 'Parquet schema fingerprint differs')
    if ordinal:
        _check(str(schema.field(0).type) == 'int64' and not schema.field(0).nullable,
               'Invalid native ordinal type')
    for index, field in enumerate(fields, start=int(bool(ordinal))):
        physical = schema.field(index)
        expected_name = field['master_column'] if ordinal else field['native_name']
        _check(physical.name == expected_name and str(physical.type) == field['arrow_type'],
               'Parquet field name or type differs')


def _sample(parquet_file, fields, ordinal, lookup, base, source, counts):
    # Use unique names for projection. An adopted Parquet file may repeat names.
    names = [field['physical_column'] for field in fields]
    frequencies = Counter(names)
    available = [index for index, name in enumerate(names) if frequencies[name] == 1]
    positions = [available[k] for k in _positions(len(available))]
    columns = ([ordinal] if ordinal else []) + [names[k] for k in positions]
    if not columns and names:
        # PyArrow projects all physical columns bearing the selected name.
        name, multiplicity = min(frequencies.items(), key=lambda item: item[1])
        if multiplicity <= 3:
            columns = [name]
    if not columns:
        return
    metadata = parquet_file.metadata
    groups = []
    for group in range(metadata.num_row_groups):
        size = metadata.row_group(group).num_rows
        if size:
            groups.append((group, size, base))
            base += size
    for position in _positions(len(groups)):
        group, size, offset = groups[position]
        batches = parquet_file.iter_batches(row_groups=[group], columns=columns,
                                            batch_size=3, use_threads=False)
        batch = next(batches, None)
        _check(batch is not None and 0 < batch.num_rows <= min(size, 3),
               'Missing or invalid Parquet sample')
        batch.validate(full=True)
        _check(all(name in batch.schema.names for name in columns), 'Missing sampled column')
        for index in range(batch.num_rows):
            if ordinal:
                _check(batch.column(ordinal)[index].as_py() == lookup(offset + index),
                       'Sampled native row locator differs')
            if offset + index < len(source):
                values = source[offset + index]
                _check(len(values) == len(fields), 'Local CSV record width differs')
                for k in positions:
                    _check(batch.column(names[k])[index].as_py() == values[k],
                           'Parquet value differs from local CSV sample')
                    counts['source_values_checked'] += 1
        counts['groups_sampled'] += 1
        counts['rows_sampled'] += batch.num_rows


def check_output(root, receipt, manifest, *, task, asset, row, sample):
    """Check every file footer. Optionally decode a small sample before commit.

    Requires the receipt and manifest returned together by data._load_ready.
    Counts describe work actually performed. No new downloads or input scans.
    """
    counts = dict(files=0, groups_sampled=0, rows_sampled=0, source_values_checked=0)
    try:
        descriptor = manifest['descriptor']
        artifact, reader, fields = (descriptor[key] for key in ('artifact', 'reader', 'fields'))
        _check(receipt['table_id'] == descriptor['table_id'] == task, 'Wrong table')
        _check(descriptor['source_occurrence_id'] == asset == artifact.get('asset_id', asset),
               'Wrong source asset')
        _check(descriptor['source_row'] == row, 'Wrong source row')
        count = manifest['row_count']
        validation = manifest['validation']
        _check(type(count) is int and count >= 0 and reader.get('expected_data_rows', count) == count
               and all(validation.get(key, count) == count for key in
                       ('record_count_from_conversion', 'record_count_from_parquet_footer')),
               'Output record counts disagree')
        _check(manifest['field_count'] == len(fields) == validation.get('field_count', len(fields)),
               'Output field counts disagree')
        identity = manifest['record_identity']
        ordinal = None if reader['format'] == 'parquet' else data.RECORD_ORDINAL_COLUMN
        _check(identity['stored_ordinal_column'] == ordinal, 'Wrong stored ordinal column')
        _check((manifest['disposition'] == 'reused_parquet') == (ordinal is None),
               'Adopted Parquet disposition differs')
        lookup = _ordinals(identity, count)
        source = _source_prefix(receipt, reader) if sample else []
        xls = _xls_source(receipt, reader, validation, count, len(fields)) if sample else None
        _check(len(source) <= count, 'Local CSV sample exceeds output row count')
        _, _, parquet = data._arrow()
        total = 0
        for item in manifest['data_files']:
            _check(item['artifact_id'] == artifact['artifact_id'], 'Wrong output artifact')
            if ordinal is None:
                _check(item['sha256'] == artifact['sha256'], 'Adopted Parquet identity differs')
            path = data._input_path_for_file(Path(root), item)
            with parquet.ParquetFile(path) as output:
                _check(output.metadata.num_rows == item['row_count'], 'Parquet row count differs')
                _schema(output.schema_arrow, manifest, ordinal)
                if xls:
                    _sample_xls(output, fields, ordinal, lookup, total, xls, counts)
                elif sample and item['row_count']:
                    _sample(output, fields, ordinal, lookup, total, source, counts)
                total += item['row_count']
                counts['files'] += 1
        _check(counts['files'] and total == count, 'Missing files or wrong table total')
        return counts
    except _Mismatch:
        raise
    except Exception:
        # Arrow and codec errors can embed raw data, private paths or field names.
        raise ValueError('Cannot verify receipt, Parquet metadata or sample') from None
