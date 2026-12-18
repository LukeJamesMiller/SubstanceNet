"""Bind optional JSON properties only when the measured object layouts agree."""
from collections import Counter
import json
import tarfile
import zipfile


def _object(pairs):
    mapping = dict(pairs)
    if len(mapping) != len(pairs):
        raise ValueError('Duplicate JSON property in archive member')
    return mapping


def _reject_constant(_):
    raise ValueError('Invalid JSON constant in archive member')


def _read_member(path, reader, member, size):
    """Check the selected member without extracting files or hashing the archive again."""
    if reader.get('tar_member') == member:
        with tarfile.open(path, 'r:*') as archive:
            entries = [e for e in archive if e.name == member]
            if len(entries) != 1 or not entries[0].isfile() or entries[0].size != size:
                raise ValueError('Expected one regular TAR member of the recorded size')
            with archive.extractfile(entries[0]) as stream:
                return stream.read(size + 1)
    if reader.get('zip_member') == member:
        with zipfile.ZipFile(path) as archive:
            entries = [e for e in archive.infolist() if e.filename == member]
            if len(entries) != 1 or entries[0].is_dir() or entries[0].file_size != size:
                raise ValueError('Expected one regular ZIP member of the recorded size')
            with archive.open(entries[0]) as stream:
                return stream.read(size + 1)
    raise ValueError('Archive reader differs from the selected member')


def bind_archive_variants(table, fields, reader, path):
    """Use existing JSON field paths for measured variants of one archive array.

    The normal JSON reader retains each present value's exact lexeme, including
    JSON null. An absent property is an Arrow null. Validate the complete key
    sets before enabling projection so unexpected properties cannot disappear.
    """
    structure = table.get('native_structure') or {}
    variants = structure.get('schema_variants') or []
    if reader.get('format') != 'json_array' or len(variants) < 2:
        return False

    sampling = table.get('sampling') or {}
    count = table.get('row_count')
    size = table.get('member_uncompressed_size_bytes')
    member = table.get('archive_member')
    container = table.get('json_container')
    expected_path = [] if container == 'records' else [container]
    if (not member or not container or reader.get('json_path', []) != expected_path
            or structure.get('record_kind') != 'JSON object' or not table.get('schema_complete')
            or sampling.get('complete_record_count') is not True
            or sampling.get('complete_object') is not True
            or type(count) is not int or count < 1 or type(size) is not int
            or not 0 < size <= reader.get('max_document_characters', 16 * 1024 * 1024)):
        raise ValueError('Incomplete or incompatible archive JSON layout evidence')

    expected = Counter()
    for variant in variants:
        keys, rows = variant.get('field_names'), variant.get('records')
        if (not isinstance(keys, list) or not all(isinstance(k, str) for k in keys)
                or len(keys) != len(set(keys)) or type(rows) is not int or rows < 1):
            raise ValueError('Invalid measured JSON variant')
        expected[frozenset(keys)] += rows
    names = [f['native_name'] for f in fields]
    if (len(names) != len(set(names)) or set(names) != set().union(*expected)
            or sum(expected.values()) != count
            or any(f.get('native_path', [name]) != [name] for f, name in zip(fields, names))):
        raise ValueError('Field union or row count differs from the measured JSON variants')

    raw = _read_member(path, reader, member, size)
    if len(raw) != size:
        raise ValueError('Truncated JSON archive member')
    records = json.loads(raw.decode(reader['encoding']), object_pairs_hook=_object,
                         parse_int=str, parse_float=str, parse_constant=_reject_constant)
    if expected_path:
        if not isinstance(records, dict) or container not in records:
            raise ValueError('Missing measured JSON array in archive member')
        records = records[container]
    if (not isinstance(records, list) or len(records) != count
            or any(not isinstance(row, dict) for row in records)
            or Counter(frozenset(row) for row in records) != expected):
        raise ValueError('Actual JSON property sets or frequencies differ from the census')
    for field in fields:
        field['native_path'] = [field['native_name']]
    return True
