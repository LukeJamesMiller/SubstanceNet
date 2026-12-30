"""Read the frozen ACS control documents in the order used by the census.

These are private operational metadata, not ACS observations. The targeted
reading-file probe emitted pooled_period elements, then one metadata record.
The sequence receipts instead give each nonempty array its own table.
"""
import hashlib
import io
import json
from pathlib import Path
import re

from substancenet_master_data import (
    MasterDataError, RECORD_ORDINAL_COLUMN, SCHEMA_VERSION, _arrow, _file_digest,
    _json_object_records,
)

MAX_BYTES = 2 * 1024**2
LOCATOR = 'one_based_census_json_record'
SCALARS = {'available_county_jurisdictions', 'available_sequence_ids'}
PAIRS = {'completed', 'selected', 'remaining_at_start'}
READING = re.compile(r'native-originals/(20[0-9]{2})/reading\.json')


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise MasterDataError('Duplicate property in ACS JSON requires an occurrence-aware selector')
    return result


def _records(text, selector, names):
    root = json.loads(text, object_pairs_hook=_unique)
    if not isinstance(root, dict) or len(set(names)) != len(names):
        raise MasterDataError('Require one ACS JSON object with distinct census columns')
    keys = list(root)
    values, = _json_object_records(io.StringIO(text), keys, MAX_BYTES)
    raw = dict(zip(keys, values))
    arrays = {key for key in root if isinstance(root[key], list)}
    metadata = set(keys) - arrays
    if selector in SCALARS or selector in PAIRS:
        width = 1 if selector in SCALARS else 2
        columns = ['$value'] if width == 1 else ['position_1', 'position_2']
        if names != columns or selector not in arrays:
            raise MasterDataError('ACS receipt array or positional schema differs from census')
        data = root[selector]
        if not data:
            raise MasterDataError('ACS receipt selector has no records')
        if width == 1:
            valid = all(isinstance(value, str) for value in data)
        else:
            valid = all(isinstance(row, list) and len(row) == 2 and
                        all(isinstance(value, str) for value in row) for row in data)
        if not valid:
            raise MasterDataError('Unexpected ACS receipt string or pair structure')
        # The decoder established that only brackets, commas, whitespace and
        # string literals occur here. Keep the source spelling of each token.
        tokens = re.finditer(r'"(?:[^"\\]|\\.)*"', raw[selector])
        for _ in data:
            yield [next(tokens).group() for _ in range(width)]
        if next(tokens, None) is not None:
            raise MasterDataError('Unconsumed ACS JSON string')
        return
    reading = READING.fullmatch(selector)
    if reading:
        if (arrays != {'pooled_period'} or len(root['pooled_period']) != 2
                or not all(isinstance(value, str) for value in root['pooled_period'])
                or root.get('year') != int(reading[1]) or '$value' in root
                or set(names) != metadata | {'$value'}):
            raise MasterDataError('ACS reading file differs from the census period and metadata layout')
        for token, in _json_object_records(io.StringIO(raw['pooled_period']), ['$value'], MAX_BYTES, array=True):
            yield [token if name == '$value' else None for name in names]
    elif selector != 'object metadata' or set(names) != metadata or not metadata:
        raise MasterDataError('Unbound ACS JSON selector or metadata columns')
    yield [raw.get(name) for name in names]


def convert(descriptor, staging):
    reader, fields = descriptor['reader'], descriptor['fields']
    selector = reader['sheet']
    if (reader['source_row'] != 47 or reader['kind'] != 'native_json'
            or reader.get('zip_member') or reader.get('tar_member')):
        raise MasterDataError('Require an ACS JSON sidecar without an archive selector')
    with Path(descriptor['artifact']['path']).open('rb') as source:
        payload = source.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise MasterDataError('ACS control JSON exceeds the 2 MiB metadata bound')
    digest = hashlib.sha256(payload).hexdigest()
    if digest != descriptor['artifact']['sha256']:
        raise MasterDataError('ACS JSON SHA-256 differs from the retained artifact')
    try:
        rows = list(_records(payload.decode('utf-8-sig'), selector, [f['native_name'] for f in fields]))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise MasterDataError('Malformed ACS JSON document') from error
    count = len(rows)
    if reader.get('expected_rows') != count:
        raise MasterDataError(f'ACS JSON row count differs from census. Read {count} records')
    arrow, _, parquet = _arrow()
    schema = arrow.schema(
        [arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] +
        [arrow.field(f['master_column'], arrow.large_string(),
                     metadata={b'field_id': f['field_id'].encode(),
                               b'native_position': str(f['native_position']).encode()}) for f in fields],
        metadata={b'substancenet_schema': SCHEMA_VERSION.encode(), b'locator_convention': LOCATOR.encode()})
    output = staging / 'data.parquet'
    table = arrow.Table.from_arrays([range(1, count+1), *zip(*rows)], schema=schema)
    parquet.write_table(table, output, version='2.6', compression=reader.get('compression', 'zstd'),
                        row_group_size=reader.get('batch_rows', 8192))
    footer = parquet.ParquetFile(output)
    if footer.metadata.num_rows != count or not footer.schema_arrow.equals(schema, check_metadata=True):
        raise MasterDataError('ACS JSON Parquet footer differs from the converted table')
    for f in fields:
        f.update(physical_column=f['master_column'], arrow_type=str(arrow.large_string()),
                 representation='exact_decoded_json_value_lexeme')
    scope = ('pooled_period elements followed by object metadata' if READING.fullmatch(selector) else selector)
    return dict(input_sha256=digest, row_count=count, sha256=_file_digest(output), size=output.stat().st_size,
                filename=output.name, disposition='converted', portable=True, ordinal_runs=[[1, count]],
                physical_schema=str(schema), physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=count,
                                field_count=len(fields), selector=scope, null_policy='only_absent_properties_are_null'))
