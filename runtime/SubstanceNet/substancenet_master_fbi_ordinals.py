"""Map FBI collection rows to one-based data records in the original CSV member.

The caller supplies verified files in collection part order. The header does not
count as a data record. No CSV values are normalized, parsed as numbers or joined
to context tables.
"""
from array import array
import csv
from io import TextIOWrapper
from zipfile import BadZipFile, ZipFile

NATIVE = ('data_year', 'suspected_drug_type_id', 'property_id', 'est_drug_qty',
          'drug_measure_type_id', 'nibrs_suspected_drug_id')
MEMBER = 'NIBRS_SUSPECTED_DRUG.csv'
HEADERS = {MEMBER: NATIVE, 'TX/' + MEMBER: tuple(field.upper() for field in NATIVE)}
BATCH = 8192


def _expected(count):
    if type(count) is not int or not 0 < count <= 0xffffffff:
        raise ValueError('Expected a positive FBI archive row count within uint32')


def _batches(paths, fields):
    import pyarrow as arrow
    from pyarrow.parquet import ParquetFile

    for path in paths:
        with ParquetFile(path) as part:
            schema = part.schema_arrow
            for name in fields:
                index = schema.get_field_index(name)
                if index < 0 or not arrow.types.is_string(schema.field(index).type):
                    raise ValueError(f'Missing, repeated or non-text FBI field {name}')
            for batch in part.iter_batches(batch_size=BATCH, columns=list(fields), use_threads=False):
                columns = [batch.column(name) for name in fields]
                if any(column.null_count for column in columns):
                    raise ValueError('Unexpected null in an FBI source position or native field')
                yield zip(*(column.to_pylist() for column in columns), strict=True)


def _source_index(zip_path, member_name, expected_rows):
    if member_name not in HEADERS:
        raise ValueError('Unrecognized FBI suspected-drug member path')
    positions = {}
    try:
        with ZipFile(zip_path) as archive:
            members = [entry for entry in archive.infolist() if entry.filename == member_name]
            if len(members) != 1:
                raise ValueError('Expected exactly one copy of the bound FBI drug member')
            with archive.open(members[0]) as raw, TextIOWrapper(raw, encoding='utf-8-sig', newline='') as text:
                reader = csv.reader(text, strict=True)
                if tuple(next(reader, ())) != HEADERS[member_name]:
                    raise ValueError('Unexpected FBI drug CSV header')
                for number, row in enumerate(reader, 1):
                    if number > expected_rows or len(row) != len(NATIVE):
                        raise ValueError(f'Unexpected FBI record count or width at source record {number}')
                    native = tuple(row)
                    if native in positions:
                        raise ValueError(f'Ambiguous FBI native tuple at source record {number}')
                    positions[native] = number
    except (BadZipFile, csv.Error, UnicodeError) as error:
        raise ValueError('Could not decode the bound FBI drug CSV') from error
    if len(positions) != expected_rows:
        raise ValueError('FBI source record count differs from the collection receipt')
    return positions


def legacy_ordinals(zip_path, parquet_paths, member_name, expected_rows):
    """Map each v1 Parquet record by consuming one exact, unambiguous native tuple."""
    _expected(expected_rows)
    positions = _source_index(zip_path, member_name, expected_rows)
    result = array('I')
    for batch in _batches(parquet_paths, NATIVE):
        for native in batch:
            number = positions.pop(native, None)
            if number is None:
                raise ValueError(f'Unmatched or repeated FBI collection record {len(result) + 1}')
            result.append(number)
    if positions:
        raise ValueError('FBI source records remain after matching all collection parts')
    return result


def recorded_ordinals(parquet_paths, expected_rows):
    """Use the explicit contiguous positions guaranteed by the v2 receipt."""
    _expected(expected_rows)
    result = array('I')
    for batch in _batches(parquet_paths, ('source_record_number',)):
        for (value,) in batch:
            number = len(result) + 1
            if number > expected_rows or value != str(number):
                raise ValueError(f'Unexpected FBI source_record_number at collection record {number}')
            result.append(number)
    if len(result) != expected_rows:
        raise ValueError('FBI recorded position count differs from the collection receipt')
    return result
