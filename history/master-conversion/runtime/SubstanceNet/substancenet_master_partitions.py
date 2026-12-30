"""Read bound ACS geography partitions or one cataloged XML document from a ZIP."""
from collections import Counter
import csv
import hashlib
import io
from pathlib import Path
import re
from xml.parsers import expat
import zipfile

from substancenet_master_data import (MasterDataError, RECORD_ORDINAL_COLUMN, _arrow,
    _file_digest, _stat_identity, _verified_input_digest)
from substancenet_master_native_layers import _write_rows

XML_BYTES = '__substancenet_xml_document'
MAX_XML_BYTES = 8 * 1024 * 1024
MAX_XML_NODES = 100_000


def _geography_members(archive, table, fields):
    profile = table['recorded_archive_profile']
    legacy = table['name'] == 'geo/*.csv'
    recorded = profile.get('members' if legacy else 'member_names')
    names = archive.namelist()
    if (not isinstance(recorded, list) or len(names) != len(set(names)) or
            sorted(names) != sorted(recorded)):
        raise MasterDataError('Geography archive directory differs from its retained profile')
    selected = [name for name in recorded if name.lower().endswith('.csv')]
    members = selected if legacy else table.get('members')
    if (not isinstance(members, list) or len(members) != 53 or sorted(members) != sorted(selected)):
        raise MasterDataError('Require the exact 53 geography CSV partitions')
    year = 2016 if legacy else table['coverage']['year']
    pattern = re.compile(('geo/' if legacy else '') + f'g{year}5([a-z]{{2}})\\.csv')
    if not all(pattern.fullmatch(name) for name in members):
        raise MasterDataError('Geography member path does not match the edition')
    columns = [field['native_name'] for field in fields]
    if (len(columns) != 53 or columns[:5] != ['FILEID', 'STUSAB', 'SUMLEVEL', 'COMPONENT', 'LOGRECNO']
            or columns[9:11] != ['STATE', 'COUNTY'] or columns[48:50] != ['GEOID', 'NAME']
            or profile.get('csv_columns', 53) != 53):
        raise MasterDataError('ACS geography template does not match expected positions')
    return members


def _geography(archive, output, reader, fields, table):
    arrow, _, _ = _arrow()
    members = _geography_members(archive, table, fields)
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] + [
        arrow.field(field['master_column'], arrow.large_string(), nullable=False,
                    metadata={b'field_id': field['field_id'].encode(),
                              b'native_position': str(field['native_position']).encode()})
        for field in fields])
    boundaries, levels = [], Counter()

    def rows():
        ordinal = 0
        for member in members:
            first = ordinal + 1
            jurisdiction = member[-6:-4].upper()
            # The frozen 2016 collector uses Latin-1. Later editions use the
            # same reversible byte mapping without asserting a source charset.
            with archive.open(member) as raw, io.TextIOWrapper(raw, encoding='latin-1', newline='') as text:
                for index, row in enumerate(csv.reader(text, strict=True), 1):
                    if (len(row) != 53 or row[:2] != ['ACSSF', jurisdiction] or
                            not re.fullmatch(r'[0-9]{3}', row[2]) or not re.fullmatch(r'[0-9]{7}', row[4])):
                        raise MasterDataError(f'ACS geography layout mismatch in {member}, record {index}')
                    ordinal += 1
                    levels[row[2]] += 1
                    yield ordinal, row, 16 * len(row) + 4 * sum(map(len, row))
            if ordinal < first:
                raise MasterDataError('Empty ACS geography partition ' + member)
            # The ZIP is the original artifact. The CSV has no enclosing TAR member.
            boundaries.append([first, ordinal, None, member])

    count, runs = _write_rows(output, schema, rows(), reader)
    profile = table['recorded_archive_profile']
    if (profile.get('csv_rows', count) != count or
            profile.get('rows_by_native_summary_level', levels) != levels):
        raise MasterDataError('Geography counts differ from retained profile')
    for field in fields:
        field.update(physical_column=field['master_column'], arrow_type='large_string',
                     representation='decoded_published_lexical_token')
    validation = dict(csv_members=len(boundaries), rows_by_native_summary_level=dict(levels),
                      encoding='latin-1', encoding_basis='reversible byte mapping',
                      null_policy='no_null_inference')
    return schema, count, runs, dict(validation=validation, nested_member_runs=boundaries)


def _xml_values(payload, expected):
    """Use the same expanded paths as the census. Never load DTDs or entities."""
    if (not expected or any(type(n) is not int or n < 1 for n in expected.values())
            or sum(expected.values()) > MAX_XML_NODES):
        raise MasterDataError('Invalid or oversized XML occurrence profile')
    values = {path: [] for path in expected}
    stack, sequence = [], 0

    def reject(*args):
        raise MasterDataError('XML DTD and external or declared entities are prohibited')

    def expanded(tag):
        return '{' + tag.replace('\x1f', '}') if '\x1f' in tag else tag

    def add(path, parent, text):
        nonlocal sequence
        if path not in values or len(values[path]) >= expected[path]:
            raise MasterDataError('Unexpected XML occurrence at ' + path)
        sequence += 1
        node = dict(ordinal=sequence, parent=parent, text=text)
        values[path].append(node)
        return node

    def start(tag, attributes):
        if len(stack) >= 128:
            raise MasterDataError('XML nesting exceeds the reader limit')
        path = (stack[-1][0] + '/' if stack else '') + expanded(tag)
        node = add(path, stack[-1][1]['ordinal'] if stack else None, None)
        stack.append((path, node, []))
        for i in range(0, len(attributes), 2):
            add(path + '/@' + expanded(attributes[i]), node['ordinal'], attributes[i+1])

    def end(tag):
        _, node, content = stack.pop()
        node['text'] = ''.join(content)

    def text(value):
        if stack:
            stack[-1][2].append(value)

    parser = expat.ParserCreate(namespace_separator='\x1f')
    parser.ordered_attributes = True
    parser.StartDoctypeDeclHandler = parser.ExternalEntityRefHandler = parser.EntityDeclHandler = reject
    parser.StartElementHandler, parser.EndElementHandler, parser.CharacterDataHandler = start, end, text
    try:
        parser.Parse(payload, True)
    except expat.ExpatError as error:
        raise MasterDataError(f'Invalid XML at line {error.lineno}, column {error.offset}') from error
    if {name: len(nodes) for name, nodes in values.items()} != expected:
        raise MasterDataError('XML occurrence counts differ from census')
    return values


def _xml(archive, output, reader, fields, table):
    arrow, _, _ = _arrow()
    member = reader['zip_member']
    matches = [m for m in archive.infolist() if m.filename == member]
    if len(matches) != 1 or matches[0].is_dir():
        raise MasterDataError('Missing or ambiguous XML member')
    length = matches[0].file_size
    if length > MAX_XML_BYTES or length != table.get('member_uncompressed_size_bytes', length):
        raise MasterDataError('XML length differs from the catalog or exceeds the document limit')
    expected = table['native_structure']['occurrences_by_path']
    names = [f['native_name'] for f in fields]
    if (len(names) != len(expected) or set(names) != set(expected)
            or any(f['master_column'] == XML_BYTES for f in fields)):
        raise MasterDataError('XML fields must map each retained path once')
    payload = archive.read(matches[0])
    values = _xml_values(payload, expected)
    # Direct element text and parent ordinals preserve relationships. Retain
    # the original bytes for mixed content, comments, and lexical spellings.
    nodes = arrow.list_(arrow.field('element', arrow.struct([
        ('ordinal', arrow.int64()), ('parent', arrow.int64()), ('text', arrow.large_string())])))
    schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] +
        [arrow.field(f['master_column'], nodes, nullable=False) for f in fields] +
        [arrow.field(XML_BYTES, arrow.large_binary(), nullable=False)])
    columns = [values[name] for name in names] + [payload]
    count, runs = _write_rows(output, schema, [(1, columns, length)], reader)
    for field in fields:
        field.update(physical_column=field['master_column'], arrow_type=str(nodes),
                     representation='ordered_xml_occurrences_with_parent_ordinal')
    return schema, count, runs, dict(validation=dict(
        record_grain='one XML document', xml_bytes_column=XML_BYTES, occurrences_by_path=expected))


def convert(descriptor, staging):
    path = Path(descriptor['artifact']['path'])
    digest = _verified_input_digest(descriptor, _stat_identity(path)) or _file_digest(path)
    if digest != descriptor['artifact']['sha256']:
        raise MasterDataError('Archive SHA-256 differs from frozen identity')
    reader, fields = descriptor['reader'], descriptor['fields']
    table = descriptor['metadata']['census_table']
    output = Path(staging) / 'data.parquet'
    converter = {'geography': _geography, 'xml': _xml}[reader['kind']]
    with zipfile.ZipFile(path) as archive:
        schema, count, runs, details = converter(archive, output, reader, fields, table)
    details['validation'].update(record_count_from_conversion=count,
                                record_count_from_parquet_footer=count, field_count=len(fields))
    return dict(input_sha256=digest, row_count=count, sha256=_file_digest(output),
                size=output.stat().st_size, filename=output.name, disposition='converted',
                portable=True, ordinal_runs=runs, physical_schema=str(schema),
                physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                **details)
