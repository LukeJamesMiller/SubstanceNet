"""Reconstruct HUD's native feature attributes and multipart geometry without county overlays."""
import argparse
import base64
from collections import Counter
import csv
import ctypes
import gzip
import io
import json
import xml.etree.ElementTree as ElementTree
from zipfile import ZipFile

import profile_coc_boundaries as ogr
from hud_coc_boundaries import SNAPSHOTS, ROW, digest, save_json

POINTER, INTEGER, TEXT = ogr.POINTER, ogr.INTEGER, ogr.TEXT
GET_TEXT = ogr.bind('OGR_F_GetFieldAsString', TEXT, POINTER, INTEGER)
GET_INTEGER = ogr.bind('OGR_F_GetFieldAsInteger64', ctypes.c_longlong, POINTER, INTEGER)
GET_DOUBLE = ogr.bind('OGR_F_GetFieldAsDouble', ctypes.c_double, POINTER, INTEGER)
HAS_VALUE = ogr.bind('OGR_F_IsFieldSetAndNotNull', INTEGER, POINTER, INTEGER)
FIELD_TYPE = ogr.bind('OGR_Fld_GetType', INTEGER, POINTER)
FID = ogr.bind('OGR_F_GetFID', ctypes.c_longlong, POINTER)
SIZE = ogr.bind('OGR_G_WkbSize', INTEGER, POINTER)
EXPORT = ogr.bind('OGR_G_ExportToIsoWkb', INTEGER, POINTER, INTEGER, POINTER)
SQL = ogr.bind('GDALDatasetExecuteSQL', POINTER, POINTER, TEXT, POINTER, TEXT)
RELEASE = ogr.bind('GDALDatasetReleaseResultSet', None, POINTER, POINTER)
SPATIAL_REFERENCE = ogr.bind('OGR_L_GetSpatialRef', POINTER, POINTER)
WKT = ogr.bind('OSRExportToWkt', INTEGER, POINTER, ctypes.POINTER(TEXT))
FREE = ogr.bind('VSIFree', None, POINTER)
FIELDS = ['geo_type','geo_code','geo_vintage','period_start','period_end','variable','value_as_published','value','value_flag','source_release','feature_id']
NUMERIC = {0, 2, 12}  # OGR integer, real and integer64.
CHUNK = 100
MISSING = 'missing_in_source'
OBSERVED = 'observed'
DICTIONARY = 'national-variable-dictionary.json'
ISSUES = 'national-archive-issues.json'
csv.field_size_limit(256 * 1024**2)


def definitions(source, layer):
    """Read definitions from metadata for this specific active feature class."""
    result = SQL(source, b'GetLayerMetadata ' + ogr.NAME(layer), None, None)
    assert result
    feature = ogr.NEXT(result)
    root = ElementTree.fromstring(GET_TEXT(feature, 0))
    ogr.DESTROY(feature)
    RELEASE(source, result)
    dictionary = {}
    for field in root.findall('.//attr'):
        name = field.findtext('attrlabl')
        alias = field.findtext('attalias')
        entry = dict(source_name=name, definition=field.findtext('attrdef') or 'not stated',
                     unit=field.findtext('.//attrunit') or 'see definition; separate unit not stated')
        dictionary[name.casefold()] = entry
        if alias:
            dictionary[alias.casefold()] = entry
    return dictionary


def read_feature(feature, schema):
    """Represent binary doubles with round-trip decimals and geometry in native-axis ISO WKB."""
    cells = {'OBJECTID': (str(FID(feature)), True, OBSERVED)}
    for position, (name, kind) in enumerate(schema):
        assert kind in NUMERIC | {4}, (name, kind)
        raw = ''
        flag = MISSING
        if HAS_VALUE(feature, position):
            flag = OBSERVED
            if kind == 4:
                raw = GET_TEXT(feature, position).decode()
            elif kind == 2:
                raw = repr(GET_DOUBLE(feature, position))
            else:
                raw = str(GET_INTEGER(feature, position))
        cells[name] = (raw, kind in NUMERIC, flag)
    geometry = ogr.GEOMETRY(feature)
    assert geometry and ogr.TYPE(geometry) == b'MULTIPOLYGON'
    buffer = ctypes.create_string_buffer(SIZE(geometry))
    assert EXPORT(geometry, 1, buffer) == 0
    cells['Shape'] = (base64.b64encode(buffer.raw).decode(), False, OBSERVED)
    return cells


def derive_archive(path, directory, manifest, issues, dictionaries):
    """Write bounded feature groups and independently reread the original layer to verify each group."""
    checksum = digest(path.read_bytes())
    assert checksum == manifest['files'][path.name]
    with ZipFile(path) as archive:
        database, = [name for name in archive.namelist() if name.endswith('.gdb/')]
    source = ogr.OPEN(f'/vsizip/{path.resolve()}/{database}'.encode(), 4, None, None, None)
    assert source and ogr.COUNT(source) == 1
    layer = ogr.LAYER(source, 0)
    feature_schema = ogr.DEFINITION(layer)
    schema = []
    for position in range(ogr.FIELD_COUNT(feature_schema)):
        field = ogr.FIELD(feature_schema, position)
        schema.append((ogr.FIELD_NAME(field).decode(), FIELD_TYPE(field)))
    dictionary = definitions(source, layer)
    names = ['OBJECTID'] + [name for name, kind in schema] + ['Shape']
    dictionaries[path.stem] = {name: dictionary[name.casefold()] for name in names}
    reference = TEXT()
    assert WKT(SPATIAL_REFERENCE(layer), ctypes.byref(reference)) == 0
    coordinate_system = reference.value.decode()
    FREE(reference)
    expected = ogr.RECORD_COUNT(layer, 1)
    flags = Counter()
    codes = Counter()
    tables = {}
    for start in range(0, expected, CHUNK):
        table = directory / f'{path.stem}-features-{start+1:04}.csv.gz'
        with table.open('wb') as binary, gzip.GzipFile(filename='', fileobj=binary, mode='wb', mtime=0, compresslevel=3) as compressed, io.TextIOWrapper(compressed, newline='') as text:
            writer = csv.writer(text)
            writer.writerow(FIELDS)
            for index in range(start, min(expected, start+CHUNK)):
                feature = ogr.NEXT(layer)
                assert feature
                cells = read_feature(feature, schema)
                ogr.DESTROY(feature)
                code = cells['COCNUM'][0]
                codes[code] += 1
                for variable, (raw, numeric, flag) in cells.items():
                    flags[flag] += 1
                    writer.writerow(['coc', code, path.stem[-4:], '', '', variable, raw, raw if numeric else '', flag, path.stem, cells['OBJECTID'][0]])
        assert table.stat().st_size < 100_000_000
        tables[table.name] = digest(table.read_bytes())
    assert not ogr.NEXT(layer)
    ogr.bind('OGR_L_ResetReading', None, POINTER)(layer)
    rebuilt = 0
    for filename in tables:
        with gzip.open(directory / filename, 'rt', newline='') as text:
            records = csv.DictReader(text)
            assert records.fieldnames == FIELDS
            for first in records:
                cells = {}
                feature = ogr.NEXT(layer)
                assert feature
                expected_cells = read_feature(feature, schema)
                ogr.DESTROY(feature)
                for name in names:
                    row = first if name == names[0] else next(records)
                    assert row['variable'] == name and row['geo_code'] == expected_cells['COCNUM'][0]
                    assert row['feature_id'] == expected_cells['OBJECTID'][0]
                    raw, numeric, flag = expected_cells[name]
                    assert row['value'] == (raw if numeric else '')
                    cells[name] = (row['value_as_published'], numeric, row['value_flag'])
                assert cells == expected_cells
                rebuilt += 1
    assert rebuilt == expected and not ogr.NEXT(layer)
    ogr.CLOSE(source)
    issues[path.name] = dict(sha256=checksum, coordinate_system=coordinate_system, features=rebuilt,
        distinct_codes=len(codes), flags=flags, columns=len(names), tables=list(tables))
    manifest['files'].update(tables)
    print(path.name, rebuilt, flags, flush=True)


def derive(label):
    """Register the derived tables, their input hashes, spatial references and source definitions."""
    directory = SNAPSHOTS / label / ROW
    manifest = json.loads((directory / 'manifest.json').read_text())
    issues = {}
    dictionaries = {}
    for path in sorted(directory.glob('*.zip')):
        derive_archive(path, directory, manifest, issues, dictionaries)
    assert len(issues) == 3
    save_json(directory / ISSUES, dict(archives=issues, notes=[
        'Geography vintage is the HUD fiscal-year boundary edition, not the Census input vintage. No county attribution was made.',
        'No day-level period of applicability is assigned to the boundary or ancillary funding, inventory and point-in-time fields.',
        'Shape is the unprojected-in-processing native geometry encoded in little-endian ISO WKB, then base64. The spatial reference is given per archive.',
        'Numeric fields are binary in the originals. Real values use round-trip decimal text. Source nulls are flagged separately from present strings.',
        'No explicit suppression marker was identified. A blank attribute is not evidence of a zero.'
    ]))
    save_json(directory / DICTIONARY, dictionaries)
    for name in (ISSUES, DICTIONARY):
        manifest['files'][name] = digest((directory / name).read_bytes())
    save_json(directory / 'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    derive(parser.parse_args().snapshot)
