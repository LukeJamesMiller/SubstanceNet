"""Frozen 2017/2018 ACS sequence selectors; native, not county derivatives."""
import csv
import gzip
import io
import json
import re
import struct
import tarfile
import zipfile
from contextlib import contextmanager
from pathlib import PurePosixPath

from substancenet_master_acs_restore import split_receipt

FAMILY = 'row-47-acs-native-sequence'
FORMAT = 'acs_sequence'
ROOT = 'snapshots/first-2025-12/row_47/'
# Bind the archive occurrence and the immutable payload, not an ordered_assets
# candidate path (the 2018 catalog's candidate list points at 2020 parts).
ARCHIVES = {
    'row-47-asset-39e5fc8152191dfb1dae8da4': (2017, 'tar', 'ac982a853aeb48a464320e132abe039447245cedab5162538363732bde9a63e8', 6913402880),
    'row-47-asset-06e92a1af307f783ce77cee2': (2018, 'zip', '300cd29148ef64ea0246c0ca2acfd4606427ee9182cce6bf76b0ab35228bc487', 6947554778),
}
SELECTOR = re.compile(r'retained-reader/sequence-([0-9]{4})/([em])')
OUTER = re.compile(r'[^/!]+_All_Geographies_Not_Tracts_Block_Groups\.zip')


def dictionary(year):
    return ROOT + f'native-originals/{year}/sequence-dictionary.json.gz'


def selects(table):
    spec = ARCHIVES.get(table.get('asset_id'))
    return bool(spec and table.get('row') == 47 and table.get('format') == spec[1]
                and table.get('schema_complete') is True
                and table.get('schema_binding') == 'Release-specific native reader dictionary'
                and dictionary(spec[0]) in (table.get('evidence') or ())
                and SELECTOR.fullmatch(table.get('name') or ''))


def bind(table, asset, fields, store):
    if not selects(table):
        raise ValueError('Unproven frozen ACS legacy sequence selector')
    year, fmt, digest, size = ARCHIVES[table['asset_id']]
    seq, kind = SELECTOR.fullmatch(table['name']).groups()
    filename = f'All_Geographies_Not_Tracts_Block_Groups.{fmt}'
    relative = f'native-originals/{year}/{filename}'
    source = ROOT + relative
    if (asset.get('asset_id'), asset.get('path'), asset.get('evidence_reference'), asset.get('format'),
            asset.get('sha256'), asset.get('size_bytes')) != (table['asset_id'], relative, source, fmt, digest, size):
        raise ValueError('Frozen ACS archive occurrence does not match the exact asset identity')
    receipt_path = source + '.sidecar.json'
    receipt = store.json(receipt_path)
    start, end = f'{year-4}-01-01', f'{year}-12-31'
    if (receipt['sha256'], receipt['file_bytes'], receipt['file_name'], receipt['coverage_start'],
            receipt['coverage_end'], receipt['year'], receipt['reader']['variables_dictionary']) != (
            digest, size, filename, start, end, year, dictionary(year).removeprefix(ROOT)):
        raise ValueError('Frozen ACS sidecar does not bind the archive digest, edition and dictionary')
    with gzip.open(store.file(dictionary(year)), 'rt', encoding='utf-8') as stream:
        definition = json.load(stream)['sequences'][seq][kind]
    if definition['fields'] != [f['native_name'] for f in fields]:
        raise ValueError('Frozen ACS dictionary differs from the ordered census fields')
    profile = receipt['profile']
    inner = re.compile(rf'{kind}{year}5([a-z]{{2}}){seq}000\.txt', re.I)
    containers = profile['sequence_containers']
    if len(set(containers)) != len(containers) or not all(OUTER.fullmatch(n) for n in containers):
        raise ValueError('Unexpected ACS sequence container inventory')
    members, jurisdictions = {}, set()
    for name in profile['member_names']:
        outer, sep, member = name.partition('!')
        match = inner.fullmatch(member) if sep else None
        if match:
            state = match[1].lower()
            if outer not in containers or outer in members or state in jurisdictions:
                raise ValueError('Ambiguous ACS sequence member in the frozen inventory')
            jurisdictions.add(state)
            members[outer] = member
    if set(members) != set(containers) or jurisdictions != set(profile['jurisdictions']):
        raise ValueError('Frozen ACS inventory does not establish a complete jurisdiction set for the selector')
    parts = receipt['parts']
    if sum(p['file_bytes'] for p in parts) != size:
        raise ValueError('Frozen ACS split route does not cover the archive size')
    return (source, split_receipt(dict(sha256=digest, bytes=size, ordered_members=parts)),
            dict(format=FORMAT, encoding='ascii', delimiter=',', header_records=0,
                 acs_sequence=dict(container_format=fmt, members=[[n, members[n]] for n in containers])),
            dict(receipt_path=receipt_path, dictionary_path=dictionary(year),
                 edition=f'{year-4}–{year} ACS 5-Year Estimates', coverage_start=start, coverage_end=end,
                 scope='All original records in each selected jurisdiction sequence member; no county filter',
                 census_limitation='Census coverage/edition labels and ordered_assets aliases are retained as evidence, not used to choose the archive.'))


def validate_selector(selector):
    if not isinstance(selector, dict) or selector.get('container_format') not in {'zip', 'tar'}:
        raise ValueError('Expected ACS sequence archive format')
    members = selector.get('members')
    if not isinstance(members, list) or not members:
        raise ValueError('Expected an ordered exact ACS member list')
    seen = set()
    for pair in members:
        if (not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(n, str) for n in pair)
                or not OUTER.fullmatch(pair[0]) or PurePosixPath(pair[1]).name != pair[1]
                or not re.fullmatch(r'[em]20[0-9]{2}5[a-z]{2}[0-9]{7}\.txt', pair[1], re.I)
                or pair[0] in seen):
            raise ValueError('Invalid or repeated ACS nested member')
        seen.add(pair[0])


class _StoredSlice:
    """Seek inside a stored ZIP member without rereading its compressed child ZIP."""
    def __init__(self, source, offset, length):
        self.source, self.offset, self.length, self.position = source, offset, length, 0

    def seek(self, offset, whence=0):
        base = {0: 0, 1: self.position, 2: self.length}[whence]
        if base + offset < 0:
            raise OSError('Negative ACS ZIP slice position')
        self.position = base + offset
        return self.position

    def tell(self):
        return self.position

    def seekable(self):
        return True

    def read(self, n=-1):
        remaining = max(0, self.length - self.position)
        self.source.seek(self.offset + self.position)
        data = self.source.read(remaining if n < 0 else min(remaining, n))
        self.position += len(data)
        return data


def _zip_member(source, archive, info):
    if info.is_dir():
        raise ValueError('Expected an ACS jurisdiction ZIP, not a directory')
    if info.compress_type != zipfile.ZIP_STORED:
        # Keep a bounded seekable stream if the outer ZIP compressed this ZIP.
        return archive.open(info)
    if info.compress_size != info.file_size:
        raise ValueError('Invalid ACS stored jurisdiction ZIP size')
    # Validate the ZIP local header and overlap before using a bounded view.
    with archive.open(info):
        pass
    source.seek(info.header_offset)
    header = source.read(30)
    if len(header) != 30 or header[:4] != b'PK\x03\x04':
        raise ValueError('Invalid ACS ZIP local header')
    names, extras = struct.unpack_from('<HH', header, 26)
    return _StoredSlice(source, info.header_offset + 30 + names + extras, info.file_size)


@contextmanager
def _member_index(path, fmt):
    with path.open('rb') as source:
        if fmt == 'zip':
            with zipfile.ZipFile(source) as archive:
                yield archive.infolist(), lambda info: _zip_member(source, archive, info)
        else:
            # Frozen 2017 is an uncompressed TAR.
            with tarfile.open(fileobj=source, mode='r:') as archive:
                yield archive.getmembers(), lambda info: archive.extractfile(info) if info.isfile() else None


def records(path, selector, field_count, member_runs, padding_counts):
    """Yield every source CSV record and record its exact nested-member ordinal."""
    ordinal = 1
    with _member_index(path, selector['container_format']) as (infos, opener):
        selected = {outer for outer, _ in selector['members']}
        index = {}
        for info in infos:
            name = info.filename if isinstance(info, zipfile.ZipInfo) else info.name
            if name in selected:
                if name in index:
                    raise ValueError(f'Repeated ACS jurisdiction ZIP: {name}')
                index[name] = info
        for outer, inner in selector['members']:
            if outer not in index:
                raise ValueError(f'Missing ACS jurisdiction ZIP: {outer}')
            raw = opener(index[outer])
            if raw is None:
                raise ValueError(f'ACS container is not a regular file: {outer}')
            try:
                with zipfile.ZipFile(raw) as archive:
                    matches = [info for info in archive.infolist() if info.filename == inner]
                    if len(matches) != 1 or matches[0].is_dir():
                        raise ValueError(f'Missing or ambiguous ACS native member: {outer}!{inner}')
                    with archive.open(matches[0]) as member, io.TextIOWrapper(member, encoding='ascii', newline='') as text:
                        first = ordinal
                        reader = csv.reader(text, strict=True)
                        try:
                            kind, year, state, seq = re.fullmatch(
                                r"([em])(20[0-9]{2})5([a-z]{2})([0-9]{4})000\.txt", inner.lower()).groups()
                            prefix = ["ACSSF", f"{year}{kind}5", state, "000", seq]
                            for row in reader:
                                # State-code comparison is case-insensitive; retain the original token.
                                record_prefix = row[:5]
                                if len(record_prefix) == 5:
                                    record_prefix[2] = record_prefix[2].lower()
                                if record_prefix != prefix or len(row) < field_count or any(row[field_count:]):
                                    raise ValueError(f"ACS record {ordinal} at {outer}!{inner} does not match its native schema")
                                # The frozen native reader identifies trailing unnamed empty tokens as padding.
                                padding = len(row) - field_count
                                padding_counts[padding] = padding_counts.get(padding, 0) + 1
                                yield row[:field_count]
                                ordinal += 1
                        except csv.Error as error:
                            raise ValueError(f'Invalid ACS CSV at {outer}!{inner} line {reader.line_num}') from error
                    if ordinal > first:
                        member_runs.append([first, ordinal - 1, outer, inner])
            finally:
                if hasattr(raw, 'close'):
                    raw.close()


def validate_descriptor(descriptor):
    reader = descriptor['reader']
    asset = descriptor['artifact']
    occurrence = descriptor.get('source_occurrence_id')
    table = descriptor.get('metadata', {}).get('census_table', {})
    if (not selects(table) or occurrence != asset.get('artifact_id') or occurrence != table['asset_id']
            or descriptor.get('source_row') != 47 or descriptor.get('table_id') != table['table_id']
            or descriptor.get('native_table') != {'kind': 'archive_member', 'name': table['name']}):
        raise ValueError('Invalid ACS sequence occurrence and native table')
    year, fmt, digest, _ = ARCHIVES[occurrence]
    source = ROOT + f'native-originals/{year}/All_Geographies_Not_Tracts_Block_Groups.{fmt}'
    if (asset.get('sha256'), asset.get('source_path')) != (digest, source):
        raise ValueError('Invalid ACS sequence archive digest and evidence path')
    if ((reader.get('encoding'), reader.get('delimiter'), reader.get('header_records')) != ('ascii', ',', 0)
            or any(key in reader for key in ('zip_member', 'tar_member', 'input_compression', 'section_boundary'))):
        raise ValueError('Invalid ACS sequence CSV grammar')
    selector = reader.get('acs_sequence')
    validate_selector(selector)
    seq, kind = SELECTOR.fullmatch(table['name']).groups()
    if selector['container_format'] != fmt or any(
            not re.fullmatch(rf'{kind}{year}5[a-z]{{2}}{seq}000\.txt', member, re.I)
            for _, member in selector['members']):
        raise ValueError('ACS member does not match the exact edition, sequence and e/m selector')
