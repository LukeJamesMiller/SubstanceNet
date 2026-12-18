"""Read census-bound text inputs that require a layout beyond the file suffix.

Use the normal CSV writer for tabular files. Keep every positional JSON line,
including a possible heading row. NOAA fields retain their published spacing.
"""
import csv
import hashlib
import io
import json
from pathlib import Path
import re

from substancenet_master_data import (
    MasterDataError, RECORD_ORDINAL_COLUMN, SCHEMA_VERSION, _arrow,
    _convert_text_table, _file_digest, _json_line_records, _open_text_payload,
)

NOAA_FIELDS = (
    'STATE-CODE', 'DIVISION-NUMBER', 'ELEMENT CODE', 'YEAR', 'JAN-VALUE', 'FEB-VALUE',
    'MAR-VALUE', 'APR-VALUE', 'MAY-VALUE', 'JUNE-VALUE', 'JULY-VALUE', 'AUG-VALUE',
    'SEPT-VALUE', 'OCT-VALUE', 'NOV-VALUE', 'DEC-VALUE',
)
NOAA_OFFSETS = (0, 2, 5, 7, *range(11, 96, 7))
GAZETTEER = re.compile(r'(\d{4})_Gaz_counties_national\.txt', re.I)
MAX_LINE = 16 * 1024 * 1024


def options(reader, fields):
    """Resolve the source layout without changing the original census columns."""
    result = dict(reader)
    source = reader['source_row']
    member = reader.get('zip_member') or reader.get('tar_member')
    if reader.get('zip_member') and reader.get('tar_member'):
        raise MasterDataError('Select one archive member for native text')
    filename = Path(member or reader.get('sheet') or '').name
    names = tuple(field['native_name'] for field in fields)
    result.setdefault('compression', 'zstd')
    result.setdefault('batch_rows', 8192)
    result.setdefault('batch_bytes', 16 * 1024 * 1024)
    if source == 61:
        if (reader.get('sheet') == 'request' or names != NOAA_FIELDS or
                not re.fullmatch(r'climdiv-(pcpncy|tmpccy|tmincy|tmaxcy)-v1\.0\.0-\d{8}', filename)):
            raise MasterDataError('Require a NOAA county climate data file and its exact 16 fields. '
                                  'Handle HTTP request headers as separate metadata.')
        return dict(result, layout='noaa_county', encoding='ascii', header_records=0,
                    byte_offsets=list(NOAA_OFFSETS), record_bytes=99)
    encoding = reader.get('encoding') or 'utf-8-sig'
    if encoding.startswith('latin-1 ('):
        encoding = 'latin-1'
    if filename.lower().endswith(('.jsonl', '.ndjson')):
        positional = names == tuple(f'position_{i+1}' for i in range(len(names)))
        return dict(result, layout='json_lines', encoding=encoding, header_records=0,
                    positional=positional)
    delimiter = reader.get('delimiter')
    gazetteer = GAZETTEER.fullmatch(filename) if source == 6 else None
    if gazetteer:
        year = int(gazetteer.group(1))
        if year in (2016, 2017):
            # The sample ended before the first non-UTF-8 name. Latin-1 maps
            # every original byte to a unique code point, including 0xf1.
            encoding = 'latin-1'
            result['encoding_evidence'] = 'Reversible decoding of 2016 and 2017 Gazetteer county names'
        elif 2018 <= year <= 2025:
            encoding = 'utf-8-sig'
        if 2016 <= year <= 2025:
            delimiter = '|' if year == 2025 else '\t'
    if not delimiter:
        delimiter = {'.tab': '\t', '.tsv': '\t', '.psv': '|', '.csv': ','}.get(Path(filename).suffix.lower())
    if delimiter is not None and (not isinstance(delimiter, str) or len(delimiter) != 1 or
                                  delimiter in ('\r', '\n', '\x00')):
        raise MasterDataError('Expected one literal text delimiter')
    return dict(result, layout='delimited', encoding=encoding, delimiter=delimiter, header_records=1,
                quotechar='"', escapechar=None, doublequote=True, max_field_characters=MAX_LINE)


def _header_delimiter(descriptor, reader):
    """Only infer a delimiter if one candidate binds the exact catalog header."""
    names = [field['native_name'] for field in descriptor['fields']]
    with _open_text_payload(descriptor, []) as raw:
        line = raw.readline(MAX_LINE + 1)
    if len(line) > MAX_LINE or len(names) < 2:
        raise MasterDataError('Need an explicit delimiter for this text header')
    header = line.decode(reader['encoding'])
    matches = []
    for delimiter in ('\t', '|', ',', ';'):
        try:
            if next(csv.reader([header], delimiter=delimiter, strict=True)) == names:
                matches.append(delimiter)
        except csv.Error:
            continue
    if len(matches) != 1:
        raise MasterDataError('No unique delimiter matches the exact published field names')
    return matches[0]


def _climate_rows(raw):
    # State 1-2, division 3-5, element 6-7, year 8-11, 12 seven-byte
    # monthly tokens, three spaces and LF. Never absorb padding into December.
    bounds = tuple(zip(NOAA_OFFSETS, NOAA_OFFSETS[1:]))
    ordinal = 0
    while block := raw.readline(100):
        ordinal += 1
        if len(block) != 99 or block[-4:] != b'   \n' or not block[:11].isdigit():
            raise MasterDataError(f'NOAA county line {ordinal} does not match its fixed 99-byte layout')
        line = block.decode('ascii')
        yield [line[start:end] for start, end in bounds]


def _reject_constant(token):
    raise MasterDataError(f'Invalid JSON constant {token}')


def _positional_rows(stream):
    """Retain JSON scalars, escapes and numeric spellings as value lexemes."""
    decoder = json.JSONDecoder(parse_constant=_reject_constant)
    whitespace = re.compile(r'[ \t\r\n]*').match
    ordinal = 0
    while line := stream.readline(MAX_LINE + 1):
        ordinal += 1
        start = whitespace(line).end()
        if len(line) > MAX_LINE or not line.startswith('[', start):
            raise MasterDataError(f'Expected one bounded JSON array at line {ordinal}')
        start = whitespace(line, start + 1).end()
        values = []
        while True:
            try:
                _, end = decoder.raw_decode(line, start)
            except json.JSONDecodeError as error:
                raise MasterDataError(f'Invalid JSON array at line {ordinal}') from error
            values.append(line[start:end])
            start = whitespace(line, end).end()
            if line.startswith(']', start) and whitespace(line, start + 1).end() == len(line):
                break
            if not line.startswith(',', start):
                raise MasterDataError(f'Unexpected JSON material at line {ordinal}')
            start = whitespace(line, start + 1).end()
        yield values


def _write_lines(descriptor, staging, reader):
    arrow, _, parquet = _arrow()
    fields = descriptor['fields']
    names = [field['native_name'] for field in fields]
    token = arrow.large_string()
    schema = arrow.schema(
        [arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] +
        [arrow.field(f['master_column'], token, nullable=False,
                     metadata={b'field_id': f['field_id'].encode(),
                               b'native_position': str(f['native_position']).encode()})
         for f in fields],
        metadata={b'substancenet_schema': SCHEMA_VERSION.encode(),
                  b'locator_convention': b'one_based_original_text_line'})
    output = staging / 'data.parquet'
    digest, columns = [], [[] for _ in schema]
    count = size = 0
    climate = reader['layout'] == 'noaa_county'
    with _open_text_payload(descriptor, digest) as raw, \
            parquet.ParquetWriter(output, schema, compression=reader['compression'], version='2.6') as writer:
        def flush():
            if columns[0]:
                writer.write_batch(arrow.RecordBatch.from_arrays(columns, schema=schema))
                for column in columns:
                    column.clear()

        if climate:
            records = _climate_rows(raw)
        else:
            text = io.TextIOWrapper(raw, encoding=reader['encoding'], newline='')
            records = _positional_rows(text) if reader['positional'] else _json_line_records(text, names, MAX_LINE)
        for count, values in enumerate(records, 1):
            if len(values) != len(fields):
                raise MasterDataError(f'Line {count} has {len(values)} fields, expected {len(fields)}')
            columns[0].append(count)
            for i, value in enumerate(values, 1):
                columns[i].append(value)
            size += 99 if climate else sum(4 * len(value) for value in values)
            if count and (len(columns[0]) >= reader['batch_rows'] or size >= reader['batch_bytes']):
                flush()
                size = 0
        flush()
    footer = parquet.ParquetFile(output)
    if footer.metadata.num_rows != count or not footer.schema_arrow.equals(schema, check_metadata=True):
        raise MasterDataError('Parquet row count or schema differs from converted text')
    for field in fields:
        field.update(physical_column=field['master_column'], arrow_type=str(token),
                     representation='fixed_width_published_token' if climate else 'exact_decoded_json_value_lexeme')
    return dict(input_sha256=digest[0], row_count=count, sha256=_file_digest(output),
                size=output.stat().st_size, filename=output.name, disposition='converted', portable=True,
                physical_schema=str(schema), physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=count,
                                field_count=len(fields), null_policy='no_null_inference'))


def convert(descriptor, staging):
    """Return the same validated physical payload as the other native readers."""
    reader = options(descriptor['reader'], descriptor['fields'])
    if reader['layout'] == 'delimited':
        if reader['delimiter'] is None:
            reader['delimiter'] = _header_delimiter(descriptor, reader)
        # The standard writer checks header spellings, field widths and CSV syntax.
        payload = dict(descriptor, reader=dict(reader, format='csv'))
        result = _convert_text_table(payload, staging)
    else:
        result = _write_lines(descriptor, staging, reader)
    if result['input_sha256'] != descriptor['artifact']['sha256']:
        raise MasterDataError('Input SHA-256 differs from the frozen text artifact')
    count = result['row_count']
    expected = reader.get('expected_rows')
    if expected is not None and count != expected:
        raise MasterDataError(f'Expected {expected} native records, read {count}')
    first = reader['header_records'] + 1
    result['ordinal_runs'] = [[first, first + count - 1]] if count else []
    result['validation'].update(layout=reader['layout'], encoding=reader['encoding'],
                                delimiter=reader.get('delimiter'), header_records=reader['header_records'])
    return result
