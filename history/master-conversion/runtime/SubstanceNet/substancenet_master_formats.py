"""Bind a census selector to its native reader. Never infer a table from a suffix alone."""
from pathlib import Path, PurePosixPath
import json
import re

TEXT_MEMBERS = ('.txt', '.psv', '.tab', '.jsonl', '.ndjson')
NOAA = re.compile(r'climdiv-(?:tmpccy|tmaxcy|tmincy|pcpncy)-v1\.0\.0-\d{8}')
ACS_2016 = 'row-47-asset-41787e8e6208bcf5b1bd4999'


def kind(table):
    """Return only additional routes. Keep existing source-specific routes first."""
    if not table.get('schema_complete'):
        return None
    row, fmt = table.get('row'), table.get('format')
    name = table.get('name') or ''
    member = (table.get('archive_member') or '').lower()
    if row == 50 and fmt == 'tar':
        from substancenet_master_fcc_pages import route_for
        return route_for(table)
    if fmt == 'xls' and not member:
        return 'xls'
    if fmt in {'tab', 'jsonl', 'ndjson', 'psv'} or (
            fmt == 'txt' and row != 1 and (table.get('sampling') or {}).get('delimiter')):
        return 'text'
    if row == 61 and NOAA.fullmatch(Path(name).name):
        return 'text'
    if row == 47 and fmt == 'json' and not table.get('json_container') and (
            name in {'available_county_jurisdictions', 'available_sequence_ids', 'completed', 'object metadata',
                     'remaining_at_start', 'selected'} or re.fullmatch(r'native-originals/(?:201[789]|202[0-3])/reading\.json', name)):
        return 'native_json'
    if row == 47 and fmt == 'tar.gz' and table.get('asset_id') == ACS_2016 and table.get('native_partitions'):
        return 'acs_partitions'
    if row == 47 and fmt == 'zip' and not member and name in ('geo/*.csv', 'geography CSV partitions'):
        return 'geography'
    if fmt in {'zip', 'tar', 'tar.gz'} and member:
        if fmt == 'zip' and member.endswith('.gdb'):
            return 'filegdb'
        if member.endswith('.json') and table.get('json_container'):
            return 'archive_json'
        if member.endswith('.xml') and (table.get('native_structure') or {}).get('occurrences_by_path'):
            return 'xml'
        if ((member.endswith(TEXT_MEMBERS) and row != 46)
                or (fmt != 'zip' and member.endswith(('.csv', '.tsv')))):
            return 'text'
    return None


def extra_configurations(catalog, conditions, parameters, *, select=kind):
    # Inspect only the catalog subset with a new format or member class.
    query = """SELECT payload FROM records WHERE """ + ' AND '.join(conditions) + """
        AND (json_extract(payload,'$.format') IN ('xls','tab','jsonl','ndjson','psv','txt','tar','tar.gz')
             OR source_row = 61 OR (source_row=47 AND json_extract(payload,'$.format')='json')
             OR (json_extract(payload,'$.format')='zip' AND
                    (source_row = 47 OR lower(json_extract(payload,'$.archive_member')) GLOB '*.gdb'
                     OR lower(json_extract(payload,'$.archive_member')) GLOB '*.txt'
                     OR lower(json_extract(payload,'$.archive_member')) GLOB '*.json*'
                     OR lower(json_extract(payload,'$.archive_member')) GLOB '*.ndjson'
                     OR lower(json_extract(payload,'$.archive_member')) GLOB '*.xml'
                     OR lower(json_extract(payload,'$.archive_member')) GLOB '*.tab'
                     OR lower(json_extract(payload,'$.archive_member')) GLOB '*.psv')))"""
    groups = {}
    for payload, in catalog.execute(query, parameters):
        table = json.loads(payload)
        route = select(table)
        if route:
            groups.setdefault((table['row'], route), set()).add(table['format'])
    return groups


def prepare(table, fields, route):
    if not route or route != kind(table):
        raise ValueError('Source format or selector changed since planning')
    if route == 'fcc_identity':
        raise ValueError('The FCC identity must use its bound sidecar JSON object')
    name = table['name']
    member = table.get('archive_member')
    if member and (PurePosixPath(member).is_absolute() or '..' in PurePosixPath(member).parts
                   or '\\' in member or '\x00' in member):
        raise ValueError('Invalid archive member in census')
    sampling = table.get('sampling') or {}
    location = {}
    if member:
        location['zip_member' if table['format'] == 'zip' else 'tar_member'] = member
    if route == 'archive_json':
        container = table['json_container']
        options = dict(encoding=sampling.get('encoding') or 'utf-8-sig', **location)
        if container == 'object metadata':
            for field in fields:
                field['native_path'] = [field['native_name']]
            return dict(format='json_object', **options)
        if container != 'records':
            options['json_path'] = [container]
        return dict(format='json_array', **options)
    reader = dict(format='native_extra', kind=route, sheet=name, source_row=table['row'],
                  batch_rows=8192, batch_bytes=16*1024*1024, compression='zstd',
                  expected_rows=table.get('row_count'), **location)
    if route == 'text':
        for key in ('encoding', 'delimiter'):
            if sampling.get(key):
                reader[key] = sampling[key]
    if route == 'filegdb':
        prefix = member + '#'
        if not name.startswith(prefix) or not name[len(prefix):]:
            raise ValueError('Require an exact FileGDB layer selector')
        structure = table.get('native_structure') or {}
        reader.update(layer=name[len(prefix):], crs_wkt=structure.get('crs_wkt'),
                      geometry_type=structure.get('geometry_type'))
    return reader


def normalize(descriptor):
    reader = descriptor['reader']
    table = descriptor.get('metadata', {}).get('census_table', {})
    if (not descriptor['artifact'].get('sha256') or table.get('table_id') != descriptor['table_id']
            or table.get('asset_id') != descriptor['source_occurrence_id']
            or table.get('row') != descriptor['source_row'] or reader.get('source_row') != descriptor['source_row']):
        raise ValueError('Require exact census table, source, and artifact identity')
    expected = prepare(table, descriptor['fields'], reader.get('kind'))
    resolved = expected
    if reader['kind'] == 'text':
        from substancenet_master_native_text import options
        resolved = options(expected, descriptor['fields'])
    if expected['format'] != 'native_extra' or reader not in (expected, resolved):
        raise ValueError('Reader conflicts with census scope')
    reader.update(resolved)


def locator(reader):
    if reader['kind'] == 'xls':
        return 'one_based_worksheet_row_coordinate'
    if reader['kind'] == 'filegdb':
        return 'native_filegdb_feature_id'
    if reader['kind'] == 'native_json':
        return 'one_based_census_json_record'
    if reader['kind'] == 'xml':
        return 'one_based_xml_document'
    if reader['kind'] in {'geography', 'acs_partitions', 'fcc_pages'}:
        return 'one_based_logical_record_across_ordered_native_members'
    if reader.get('layout') in {'json_lines','noaa_county'}:
        return 'one_based_original_text_line'
    return 'one_based_logical_source_record_including_header'


def convert(descriptor, staging):
    route = descriptor['reader']['kind']
    if route == 'text':
        from substancenet_master_native_text import convert
    elif route in {'filegdb', 'xls'}:
        from substancenet_master_native_layers import convert
    elif route == 'native_json':
        from substancenet_master_native_json import convert
    elif route == 'fcc_pages':
        from substancenet_master_fcc_pages import convert
    elif route == 'acs_partitions':
        from substancenet_master_acs_partitions import convert
    elif route in {'geography', 'xml'}:
        from substancenet_master_partitions import convert
    else:
        raise ValueError('Missing conversion tool for ' + str(route))
    return convert(descriptor, staging)


def restore_archive(store, resolver, table, source, digest, size):
    """Use a frozen release receipt when bulk bytes were stored outside Git."""
    from substancenet_master_catalog import SourceReferenceError
    row = table['row']
    prefix = f'snapshots/first-2025-12/row_{row:02d}/'
    if not source.startswith(prefix) or '..' in PurePosixPath(source).parts:
        raise SourceReferenceError('Unrecognized frozen archive path')
    selector = kind(table)
    if selector == 'acs_partitions':
        name = source + '.reassembly.json'
    elif selector == 'geography':
        match = re.fullmatch(r'(?:native-(\d{4})/)?(\d{4})_ACS_Geography_Files\.zip', source[len(prefix):])
        if not match or (match[1] and match[1] != match[2]):
            raise SourceReferenceError('Unexpected geography archive edition')
        name = prefix + (f'native-originals/{match[1]}/' if match[1] else '') + Path(source).name + '.sidecar.json'
    else:
        name = source + '.sidecar.json'
    try:
        evidence = store.json(name)
    except SourceReferenceError:
        return store.file(source, sha256=digest, size_bytes=size)
    if (evidence.get('sha256'), evidence.get('file_bytes')) != (digest, size):
        raise SourceReferenceError('Archive release receipt conflicts with the census')
    def release(item):
        number = item.get('release_asset_id')
        if type(number) != int or number < 1:
            raise SourceReferenceError('Missing release asset identity')
        return dict(kind='github_release', asset_id=number)
    if selector == 'acs_partitions':
        parts = evidence['ordered_parts']
        if not parts or sum(p['file_bytes'] for p in parts) != size:
            raise SourceReferenceError('Split archive length mismatch')
        destination = dict(kind='github_split', parts=[
            dict(**release(p), sha256=p['sha256'], size_bytes=p['file_bytes']) for p in parts])
    elif evidence.get('release_asset_id'):
        destination = release(evidence)
    else:
        return store.file(source, sha256=digest, size_bytes=size)
    return resolver.restore(dict(sha256=digest, size_bytes=size, destination=destination))
