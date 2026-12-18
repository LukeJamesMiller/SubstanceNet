"""Read standalone BIFF8 worksheets and archived FileGDB layers at native grain."""
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

GEOMETRY_COLUMN = '__substancenet_geometry_wkb'


def _stream_layer(path, member, layer_name, expected_wkt):
    """Run in the GDAL interpreter. Send one header and one record per feature."""
    from osgeo import gdal, ogr, osr

    gdal.UseExceptions()
    ogr.UseExceptions()
    dataset = gdal.OpenEx('/vsizip/{' + path + '}/' + member, gdal.OF_VECTOR,
                          allowed_drivers=['OpenFileGDB'])
    layer = dataset.GetLayerByName(layer_name)
    if layer is None or layer.GetName() != layer_name:
        raise ValueError('Missing exact FileGDB layer ' + layer_name)
    crs = layer.GetSpatialRef()
    if crs is None:
        raise ValueError('FileGDB layer has no coordinate reference system')
    if expected_wkt:
        expected = osr.SpatialReference()
        expected.ImportFromWkt(expected_wkt)
        expected.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        crs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        if not crs.IsSame(expected):
            raise ValueError('FileGDB CRS differs from the retained layer')
    definition = layer.GetLayerDefn()
    if (definition.GetGeomFieldCount() != 1 or
            ogr.GT_Flatten(definition.GetGeomType()) != ogr.wkbMultiPolygon):
        raise ValueError('Expected a single MultiPolygon geometry field')
    columns = []
    for i in range(definition.GetFieldCount()):
        field = definition.GetFieldDefn(i)
        columns.append([field.GetName(), field.GetTypeName(), field.GetWidth()])
    print(json.dumps(dict(fields=columns, crs_wkt=crs.ExportToWkt(), rows=layer.GetFeatureCount(),
                          fid=layer.GetFIDColumn(), geometry=layer.GetGeometryColumn(),
                          gdal=gdal.VersionInfo('RELEASE_NAME'))))
    for feature in layer:
        geom = feature.GetGeometryRef()
        if geom is not None and ogr.GT_Flatten(geom.GetGeometryType()) != ogr.wkbMultiPolygon:
            raise ValueError('Unexpected geometry type at FileGDB feature ' + str(feature.GetFID()))
        # WKB carries the native coordinates. Do not transform, union, or simplify.
        wkb = None if geom is None else base64.b64encode(geom.ExportToIsoWkb(ogr.wkbNDR)).decode('ascii')
        print(json.dumps([feature.GetFID(), [feature.GetField(i) for i in range(len(columns))], wkb]))


def _write_rows(output, schema, rows, reader):
    from substancenet_master_data import _arrow, MasterDataError
    arrow, _, parquet = _arrow()
    runs, columns = [], [[] for _ in schema]
    size = count = 0
    with parquet.ParquetWriter(output, schema, compression=reader.get('compression', 'zstd')) as writer:
        def flush():
            if columns[0]:
                writer.write_batch(arrow.RecordBatch.from_arrays(columns, schema=schema))
                for column in columns:
                    column.clear()

        for ordinal, values, estimate in rows:
            if type(ordinal) is not int or ordinal < 1 or (runs and ordinal <= runs[-1][1]):
                raise MasterDataError('Expected unique increasing positive native row or feature IDs')
            if len(values) + 1 != len(columns):
                raise MasterDataError('Native record width differs from the catalog')
            if runs and ordinal == runs[-1][1] + 1:
                runs[-1][1] = ordinal
            else:
                runs.append([ordinal, ordinal])
            columns[0].append(ordinal)
            for column, value in zip(columns[1:], values):
                column.append(value)
            count += 1
            size += estimate
            if len(columns[0]) >= reader['batch_rows'] or size >= reader['batch_bytes']:
                flush()
                size = 0
        flush()
    if reader.get('expected_rows') is not None and count != reader['expected_rows']:
        raise MasterDataError(f'Expected {reader["expected_rows"]} records. Read {count}')
    footer = parquet.ParquetFile(output)
    if footer.metadata.num_rows != count or not footer.schema_arrow.equals(schema, check_metadata=True):
        raise MasterDataError('Parquet footer differs from the native rows or schema')
    return count, runs


def county_list_layout(sheet, height):
    """Identify a Census List 1 by its labels and codes. Leave ambiguous sheets intact."""
    if sheet.ncols != 12 or height < 4:
        return None

    def values(number):
        return [str(value).strip() for value in sheet.row_values(number)]

    def data(row):
        return (len(row) >= 11 and row[7] and row[8] and
                all(re.fullmatch(pattern, row[i]) for i, pattern in
                    ((0, r'[0-9]{5}'), (9, r'[0-9]{2}'), (10, r'[0-9]{3}'))))

    labels = {0: 'CBSA Code', 7: 'County/County Equivalent', 8: 'State Name',
              9: 'FIPS State Code', 10: 'FIPS County Code'}
    for index in range(min(20, height)):
        row = values(index)
        if len(row) == 12 and all(row[i] == label for i, label in labels.items()):
            break
    else:
        return None
    first = end = index + 1
    while end < height and data(values(end)):
        end += 1
    if end == first:
        return None
    # A gap, repeated heading, or unrecognized row could hide another observation.
    for number in range(end, height):
        row = values(number)
        if any(row[1:]) or (row and row[0] and not row[0].startswith(
                ('Note:', 'Source:', 'Internet Release Date:'))):
            return None
    return dict(header_row=index+1, first_data_row=first+1, last_data_row=end,
                data_row_count=end-first, leading_row_count=index, trailing_row_count=height-end,
                coordinates='one_based_inclusive', headers=sheet.row_values(index))


def _xls(path, output, reader, fields):
    from substancenet_master_data import MasterDataError, RECORD_ORDINAL_COLUMN, _arrow
    from substancenet_master_irs_xls import formula_records, typed_cell
    try:
        import xlrd
    except ImportError as exc:
        raise MasterDataError('Install xlrd==2.0.2 in the Parquet interpreter') from exc
    if xlrd.__version__ not in {'2.0.1', '2.0.2'}:
        raise MasterDataError('BIFF8 formula offsets require xlrd 2.0.1 or 2.0.2')
    if reader.get('zip_member') or not reader.get('sheet'):
        raise MasterDataError('Select one named worksheet in a standalone XLS')
    arrow, _, _ = _arrow()
    book = xlrd.open_workbook(str(path), on_demand=True, formatting_info=True,
                              ragged_rows=True, logfile=io.StringIO())
    try:
        names = book.sheet_names()
        if book.biff_version != 80 or names.count(reader['sheet']) != 1:
            raise MasterDataError('Expected a unique named BIFF8 worksheet')
        index = names.index(reader['sheet'])
        formulas = formula_records(book, index)
        sheet = book.sheet_by_index(index)
        # Trailing formatted blanks may extend beyond the census value rectangle.
        height = width = 0
        for row in range(sheet.nrows):
            types = sheet.row_types(row)
            for col in range(len(types) - 1, -1, -1):
                if types[col] not in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                    height, width = row + 1, max(width, col + 1)
                    break
        if width != len(fields) or reader.get('expected_rows') not in (height, None):
            raise MasterDataError(f'BIFF8 value rectangle differs from census. Found {height} x {width}')
        cell_type = arrow.struct([('kind', arrow.string()), ('text', arrow.large_string()),
            ('number', arrow.float64()), ('boolean', arrow.bool_()), ('error_code', arrow.uint8()),
            ('xf_index', arrow.uint16()), ('number_format_key', arrow.uint16()),
            ('number_format', arrow.string()), ('biff8_formula_payload', arrow.binary())])
        schema = arrow.schema([arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)] +
            [arrow.field(f['master_column'], cell_type) for f in fields],
            metadata={b'biff_version': b'8', b'excel_datemode': str(book.datemode).encode('ascii')})
        validation = dict(formula_count=len(formulas), xlrd_version=xlrd.__version__,
                          null_policy='absent_cell_is_null; explicit_blank_is_typed')
        layout = county_list_layout(sheet, height)
        if layout:
            validation['worksheet_layout'] = layout
            schema = schema.with_metadata({**schema.metadata,
                b'substancenet_worksheet_layout': json.dumps(layout).encode('utf-8')})
        def rows():
            for row in range(height):
                types = sheet.row_types(row)
                cells = []
                size = 64 * width
                for col in range(width):
                    formula = formulas.pop((row, col), None)
                    kind = types[col] if col < len(types) else 0
                    if formula is not None and not kind:
                        raise MasterDataError('BIFF8 formula has no cached result')
                    cell = typed_cell(book, sheet, row, col, kind, formula)
                    cells.append(cell)
                    if cell:
                        size += 4 * (len(cell['text'] or '') + len(cell['number_format'] or '')) + len(formula or b'')
                yield row + 1, cells, size
            if formulas:
                raise MasterDataError('BIFF8 formulas fall outside the census rectangle')

        count, runs = _write_rows(output, schema, rows(), reader)
        for field in fields:
            field.update(physical_column=field['master_column'], arrow_type=str(cell_type),
                         representation='biff8_typed_cell_with_cached_value_and_original_formula_payload')
        return schema, count, runs, validation
    finally:
        book.release_resources()


def _layer_schema(header, fields):
    from substancenet_master_data import MasterDataError, RECORD_ORDINAL_COLUMN, _arrow
    arrow, _, _ = _arrow()
    columns = header['fields']
    if [c[0] for c in columns] != [f['native_name'] for f in fields]:
        raise MasterDataError('FileGDB names or order differ from census')
    if any(f['master_column'] == GEOMETRY_COLUMN for f in fields):
        raise MasterDataError('FileGDB attribute conflicts with the geometry column')
    types = {'Real': ('float', arrow.float64()), 'String': ('str', arrow.large_string()),
             'Integer': ('int', arrow.int32()), 'Integer64': ('int64', arrow.int64())}
    schema = [arrow.field(RECORD_ORDINAL_COLUMN, arrow.int64(), nullable=False)]
    for field, (name, kind, width) in zip(fields, columns):
        if kind not in types:
            raise MasterDataError(f'Unsupported FileGDB attribute type {kind} for {name}')
        label, arrow_type = types[kind]
        expected = field.get('data_type') or field.get('native_type') or field.get('type')
        if expected:
            base, _, expected_width = expected.partition(':')
            if base != label or (kind == 'String' and expected_width and width != int(expected_width)):
                raise MasterDataError(f'FileGDB field {name} differs from its census type {expected}')
        field.update(physical_column=field['master_column'], arrow_type=str(arrow_type),
                     representation='filegdb_attribute', ogr_type=kind, ogr_width=width)
        schema.append(arrow.field(field['master_column'], arrow_type))
    schema.append(arrow.field(GEOMETRY_COLUMN, arrow.large_binary()))
    return arrow.schema(schema, metadata={b'geometry_column': GEOMETRY_COLUMN.encode(),
        b'geometry_encoding': b'ISO WKB', b'crs_wkt': header['crs_wkt'].encode(),
        b'feature_id_column': RECORD_ORDINAL_COLUMN.encode()})


def _filegdb(path, output, reader, fields):
    from substancenet_master_data import MasterDataError
    member, layer = reader.get('zip_member'), reader.get('layer')
    if (not member or not layer or not member.lower().endswith('.gdb') or
            any(part in ('', '.', '..') for part in member.split('/')) or
            '\\' in member or any(c in str(path) for c in '{}')):
        raise MasterDataError('Specify the exact FileGDB folder and layer')
    with zipfile.ZipFile(path) as archive:
        files = [n for n in archive.namelist() if n.startswith(member + '/') and not n.endswith('/')]
        if not files or len(set(files)) != len(files) or any('/' in n[len(member)+1:] for n in files):
            raise MasterDataError('Missing or ambiguous FileGDB components')
    # The system GDAL bindings can have a different Python ABI from PyArrow.
    python = sys.executable if importlib.util.find_spec('osgeo') else '/usr/bin/python3'
    command = [python, '-I', '-B', str(Path(__file__).resolve()), str(path),
               member, layer, reader.get('crs_wkt') or '']
    with tempfile.TemporaryFile(dir=output.parent) as errors, subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=errors, env=dict(os.environ, PROJ_NETWORK='OFF')) as proc:
        def check_process():
            if proc.wait() != 0:
                errors.seek(0)
                reason = errors.read(4096).decode('utf-8', 'replace').strip()
                raise MasterDataError('GDAL OpenFileGDB reader failed. Check python3-gdal. ' + reason)
        try:
            first = proc.stdout.readline()
            if not first:
                check_process()
                raise MasterDataError('GDAL returned no layer definition')
            header = json.loads(first)
            schema = _layer_schema(header, fields)
            validation = dict(native_layer=layer, native_feature_id=header['fid'],
                native_geometry=header['geometry'], geometry_column=GEOMETRY_COLUMN,
                geometry_encoding='ISO WKB', geometry_type='MultiPolygon',
                crs_wkt=header['crs_wkt'], gdal_version=header['gdal'], null_geometries=0)
            def rows():
                for line in proc.stdout:
                    fid, attributes, encoded = json.loads(line)
                    if encoded is None:
                        validation['null_geometries'] += 1
                    geometry = None if encoded is None else base64.b64decode(encoded, validate=True)
                    yield fid, attributes + [geometry], len(line)
                check_process()

            count, runs = _write_rows(output, schema, rows(), reader)
            if count != header['rows']:
                raise MasterDataError('FileGDB feature count differs from the source layer')
            return schema, count, runs, validation
        finally:
            if proc.poll() is None:
                proc.kill()


def convert(descriptor, staging):
    """Return the native converter result used by the shared manifest writer."""
    from substancenet_master_data import MasterDataError, _file_digest, _stat_identity, _verified_input_digest
    artifact, reader, fields = descriptor['artifact'], descriptor['reader'], descriptor['fields']
    path, output = Path(artifact['path']), Path(staging) / 'data.parquet'
    digest = _verified_input_digest(descriptor, _stat_identity(path)) or _file_digest(path)
    if digest != artifact.get('sha256'):
        raise MasterDataError('Native input SHA-256 differs from frozen artifact')
    adapter = {'xls': _xls, 'filegdb': _filegdb}.get(reader.get('kind'))
    if adapter is None:
        raise MasterDataError('Expected a standalone BIFF8 worksheet or FileGDB layer')
    schema, count, runs, validation = adapter(path, output, reader, fields)
    validation.update(record_count_from_conversion=count, record_count_from_parquet_footer=count,
                      field_count=len(fields))
    return dict(input_sha256=digest, row_count=count, sha256=_file_digest(output),
                size=output.stat().st_size, filename=output.name, disposition='converted',
                portable=True, ordinal_runs=runs, physical_schema=str(schema),
                physical_schema_sha256=hashlib.sha256(schema.serialize().to_pybytes()).hexdigest(),
                validation=validation)


if __name__ == '__main__':
    _stream_layer(*sys.argv[1:])
