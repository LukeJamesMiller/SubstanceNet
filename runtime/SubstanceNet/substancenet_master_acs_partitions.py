"""Read the 2016 ACS sequence members from the original gzip-compressed TAR.

A worker indexes the immutable archive once. Save a copy of the zlib state at
8 MiB intervals so later tables can read selected byte ranges in census order.
No member path is extracted. No decompressed copy is stored on disk.
"""
from bisect import bisect_right
import csv
from functools import lru_cache
import hashlib
import io
from pathlib import Path
import re
import tarfile
import zlib

from substancenet_master_data import (
    MasterDataError, RECORD_ORDINAL_COLUMN, SCHEMA_VERSION, _arrow, _file_digest, _stat_identity,
)
from substancenet_master_parallel import WorkerInterrupted, worker_stopping


ASSET = 'row-47-asset-41787e8e6208bcf5b1bd4999'
ARCHIVE = 'All_Geographies_Not_Tracts_Block_Groups.tar.gz'
DIGEST = 'd2eb4f8c453823952ff52f8fc9a4fa8c11531ae7ce7684d71d4cc7bad30aec03'
ARCHIVE_SIZE = 6_769_619_378
DIRECTORY = 'data/tab4/sumfile/prod/2012thru2016/group1/'
HEADER = ['FILEID', 'FILETYPE', 'STUSAB', 'CHARITER', 'SEQUENCE', 'LOGRECNO']
JURISDICTIONS = frozenset(
    'ak al ar az ca co ct dc de fl ga hi ia id il in ks ky la ma md me mi mn mo ms mt '
    'nc nd ne nh nj nm nv ny oh ok or pa pr ri sc sd tn tx ut va vt wa wi wv wy us'.split())
SPACING = 8 * 1024 * 1024
MAX_UNCOMPRESSED = 32 * 1024**3
MAX_MEMBERS = 13_000


class _GzipWindow(io.RawIOBase):
    """Read a bounded slice from a saved inflater state, or build the index."""
    def __init__(self, source, *, point=None, start=0, length=None):
        self.source = source
        self.remaining = length
        self.digest = None
        self.buffer = memoryview(b'')
        if point is None:
            self.decoder = zlib.decompressobj(31)
            self.digest = hashlib.sha256()
            self.points = {}
            self.position = self.next_point = 0
        else:
            self.position, offset, state = point
            self.decoder = state.copy()
            source.seek(offset)
        self.skip = start - self.position

    def readable(self):
        return True

    def readinto(self, target):
        if self.remaining == 0 or not len(target):
            return 0
        while not self.buffer:
            if self.decoder.eof:
                if self.remaining:
                    raise MasterDataError('Truncated ACS member')
                if self.decoder.unused_data or self.source.read(1):
                    raise MasterDataError('Unexpected bytes after the ACS gzip stream')
                return 0
            if self.digest is not None and self.position >= self.next_point:
                if worker_stopping():
                    raise WorkerInterrupted()
                self.points[self.position] = (self.position, self.source.tell(), self.decoder.copy())
                self.next_point = self.position + SPACING
            compressed = self.source.read(8192)
            if not compressed:
                raise MasterDataError('Truncated ACS gzip stream')
            if self.digest is not None:
                self.digest.update(compressed)
            block = self.decoder.decompress(compressed)
            self.position += len(block)
            if self.position > MAX_UNCOMPRESSED:
                raise MasterDataError('ACS archive exceeds its expected uncompressed envelope')
            discard = min(len(block), self.skip)
            self.skip -= discard
            self.buffer = memoryview(block)[discard:]
        count = min(len(self.buffer), len(target))
        if self.remaining is not None:
            count = min(count, self.remaining)
            self.remaining -= count
        target[:count] = self.buffer[:count]
        self.buffer = self.buffer[count:]
        return count


def _identity(path):
    return tuple(sorted(_stat_identity(path).items()))


@lru_cache(maxsize=1)
def _index(path, identity, digest):
    """Bind exact byte offsets to a fully verified frozen archive."""
    members = {}
    with path.open('rb') as source, _GzipWindow(source) as raw, io.BufferedReader(raw) as stream:
        with tarfile.open(fileobj=stream, mode='r|', bufsize=256 * 1024) as archive:
            for number, entry in enumerate(archive, 1):
                if number > MAX_MEMBERS:
                    raise MasterDataError('Too many ACS TAR entries')
                if entry.isdir():
                    continue
                if not entry.isfile() or entry.sparse is not None or entry.name in members:
                    raise MasterDataError(f'Invalid or repeated ACS TAR member: {entry.name}')
                members[entry.name] = entry.offset_data, entry.size
        # Consume the gzip trailer and TAR padding. zlib checks the CRC and ISIZE.
        while stream.read(1024 * 1024):
            pass
        if raw.digest.hexdigest() != digest or _identity(path) != identity:
            raise MasterDataError('The frozen ACS archive digest or file identity changed')
        if any(start + size > raw.position for start, size in members.values()):
            raise MasterDataError('ACS TAR member extends beyond the archive')
        return members, raw.points, tuple(raw.points)


def partitions(table, fields):
    """Validate the exact selector before reading a multi-gigabyte source."""
    name = table.get('name') or ''
    match = re.fullmatch(r'([em])(\d{4})-(row-47-schema-[a-f0-9]{24})', name)
    if (not match or table.get('schema_id') != match[3] or not 1 <= int(match[2]) <= 122
            or table.get('asset_id') != ASSET or table.get('format') != 'tar.gz'
            or table.get('row') != 47 or not table.get('schema_complete')
            or [f['native_name'] for f in fields[:6]] != HEADER or not 7 <= len(fields) <= 256):
        raise MasterDataError('Expected a complete 2016 ACS estimate or margin sequence')
    kind, sequence = match[1], match[2]
    pattern = re.compile(re.escape(DIRECTORY) + rf'{kind}20165([a-z]{{2}}){sequence}000\.txt')
    result, states = [], set()
    alias = None
    for part in table['native_partitions']:
        member = part['member']
        size = part.get('size_bytes')
        if type(size) is not int or size <= 0:
            raise MasterDataError(f'Missing ACS member size for {member}')
        if 'duplicate_of' in part:
            # A single byte-identical alias is named in the frozen receipt.
            if (alias or kind + sequence != 'm0001' or member != DIRECTORY + 'chip9.acs'
                    or part['duplicate_of'] != DIRECTORY + 'm20165wy0001000.txt'):
                raise MasterDataError('Invalid ACS duplicate member identity')
            alias = part
            continue
        valid = pattern.fullmatch(member)
        if not valid or valid[1] in states:
            raise MasterDataError(f'Wrong or duplicate 2016 ACS partition: {member}')
        state = valid[1]
        rows = part.get('row_count')
        if (state == 'us' and rows is not None) or (state != 'us' and (type(rows) is not int or rows < 0)):
            raise MasterDataError(f'Invalid ACS partition row evidence: {member}')
        states.add(state)
        result.append((member, size, rows, ['ACSSF', f'2016{kind}5', state, '000', sequence]))
    if states != JURISDICTIONS or sum(rows or 0 for _, _, rows, _ in result) != table.get('recorded_partition_rows'):
        raise MasterDataError('Incomplete ACS jurisdictions or mismatched recorded subtotal')
    return result, alias


def _records(path, index, selected, alias, width, runs, padding):
    members, points, offsets = index

    def window(source, member, size):
        if member not in members or members[member][1] != size:
            raise MasterDataError(f'Missing ACS member or size mismatch: {member}')
        start = members[member][0]
        point = points[offsets[bisect_right(offsets, start) - 1]]
        return io.BufferedReader(_GzipWindow(source, point=point, start=start, length=size))

    count = 0
    with path.open('rb') as source:
        if alias:
            for member in (alias['member'], alias['duplicate_of']):
                with window(source, member, alias['size_bytes']) as duplicate:
                    if hashlib.file_digest(duplicate, 'sha256').hexdigest() != (
                            'e380c5e4a65812e95b1000ac6bbff8b64184bf53b474ab0ca89c969c585b736f'):
                        raise MasterDataError('ACS alias differs from the pinned Wyoming member')
        for member, size, expected, prefix in selected:
            if worker_stopping():
                raise WorkerInterrupted()
            first = count + 1
            delivered_width = None
            logical_records = set()
            with window(source, member, size) as raw, io.TextIOWrapper(raw, encoding='ascii', newline='') as text:
                for values in csv.reader(text, strict=True):
                    if delivered_width is None:
                        delivered_width = len(values)
                    # Frozen templates contain 188 slots or the active width,
                    # whichever is greater. Only empty trailing slots are padding.
                    if (not width <= len(values) <= max(188, width) or len(values) != delivered_width
                            or any(values[width:]) or values[:2] != prefix[:2] or values[2].lower() != prefix[2]
                            or values[3:5] != prefix[3:] or len(values[5]) != 7 or not values[5].isdigit()
                            or values[5] in logical_records):
                        raise MasterDataError(f'ACS width, sequence or identity mismatch at {member} row {count - first + 2}')
                    logical_records.add(values[5])
                    padding[len(values) - width] = padding.get(len(values) - width, 0) + 1
                    count += 1
                    yield values[:width]
            if count < first or (expected is not None and count - first + 1 != expected):
                raise MasterDataError(f'ACS record count differs from its receipt: {member}')
            runs.append([first, count, ARCHIVE, member])


def convert(descriptor, staging):
    reader, fields = descriptor['reader'], descriptor['fields']
    table = descriptor['metadata']['census_table']
    asset = descriptor['artifact']
    path = Path(asset['path']).resolve()
    selected, alias = partitions(table, fields)
    if (asset.get('sha256') != DIGEST or path.stat().st_size != ARCHIVE_SIZE
            or descriptor.get('source_occurrence_id') != ASSET or descriptor.get('table_id') != table['table_id']):
        raise MasterDataError('Wrong frozen ACS 2016 archive or table identity')
    arrow, _, parquet = _arrow()
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] + [
        arrow.field(f['master_column'], arrow.large_string(), nullable=False,
                    metadata={b'field_id': f['field_id'].encode(), b'native_position': str(f['native_position']).encode()})
        for f in fields], metadata={b'substancenet_schema': SCHEMA_VERSION.encode(),
                                    b'locator_convention': b'one_based_logical_record_across_ordered_native_members'})
    output = staging / 'data.parquet'
    runs, padding, columns = [], {}, [[] for _ in schema]
    count = size = 0
    identity = _identity(path)
    try:
        index = _index(path, identity, DIGEST)
        with parquet.ParquetWriter(output, schema, compression=reader.get('compression', 'zstd'), version='2.6') as writer:
            def flush():
                if columns[0]:
                    writer.write_batch(arrow.RecordBatch.from_arrays(columns, schema=schema))
                    for column in columns:
                        column.clear()

            for count, values in enumerate(_records(path, index, selected, alias, len(fields), runs, padding), 1):
                columns[0].append(count)
                for column, value in zip(columns[1:], values):
                    column.append(value)
                    size += 4 * len(value) + 16
                if len(columns[0]) >= reader['batch_rows'] or size >= reader['batch_bytes']:
                    flush()
                    size = 0
            flush()
    except (csv.Error, zlib.error, tarfile.TarError) as exc:
        raise MasterDataError(f'Invalid ACS 2016 sequence archive: {exc}') from exc
    footer = parquet.ParquetFile(output)
    if (_identity(path) != identity or count != footer.metadata.num_rows or not footer.schema_arrow.equals(schema, check_metadata=True)
            or sum(end - start + 1 for start, end, _, _ in runs) != count):
        raise MasterDataError('ACS input identity changed or rows disagree with partition or footer counts')
    for field in fields:
        field.update(physical_column=field['master_column'], arrow_type='large_string',
                     representation='decoded_published_lexical_token')
    return dict(input_sha256=DIGEST, row_count=count, sha256=_file_digest(output),
                size=output.stat().st_size, filename=output.name, disposition='converted', portable=True,
                nested_member_runs=runs, physical_schema=str(schema),
                physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=dict(record_count_from_conversion=count, record_count_from_parquet_footer=count,
                                field_count=len(fields), null_policy='no_null_inference',
                                recorded_subtotal=table['recorded_partition_rows'],
                                national_rows=count - table['recorded_partition_rows'],
                                unnamed_trailing_empty_tokens={str(k): v for k, v in sorted(padding.items())}))
