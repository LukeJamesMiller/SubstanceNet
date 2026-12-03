"""Read the active feature classes rather than inferring coverage from ZIP member names."""
import argparse
from collections import Counter
import ctypes
import json
from zipfile import ZipFile

from hud_coc_boundaries import SNAPSHOTS, ROW, digest, save_json

# Ubuntu libgdal34t64 3.8.4+dfsg-3ubuntu3. Use the read-only OpenFileGDB driver.
GDAL = ctypes.CDLL('libgdal.so.34')
POINTER = ctypes.c_void_p
TEXT = ctypes.c_char_p
INTEGER = ctypes.c_int
PROFILE = 'national-archive-profile.json'


def bind(name, result, *parameters):
    """Declare the exact C signature before using a GDAL object handle."""
    function = getattr(GDAL, name)
    function.restype = result
    function.argtypes = parameters
    return function


bind('GDALAllRegister', None)()
OPEN = bind('GDALOpenEx', POINTER, TEXT, ctypes.c_uint, POINTER, POINTER, POINTER)
CLOSE = bind('GDALClose', None, POINTER)
COUNT = bind('GDALDatasetGetLayerCount', INTEGER, POINTER)
LAYER = bind('GDALDatasetGetLayer', POINTER, POINTER, INTEGER)
NAME = bind('OGR_L_GetName', TEXT, POINTER)
DEFINITION = bind('OGR_L_GetLayerDefn', POINTER, POINTER)
FIELD_COUNT = bind('OGR_FD_GetFieldCount', INTEGER, POINTER)
FIELD = bind('OGR_FD_GetFieldDefn', POINTER, POINTER, INTEGER)
FIELD_NAME = bind('OGR_Fld_GetNameRef', TEXT, POINTER)
NEXT = bind('OGR_L_GetNextFeature', POINTER, POINTER)
DESTROY = bind('OGR_F_Destroy', None, POINTER)
GEOMETRY = bind('OGR_F_GetGeometryRef', POINTER, POINTER)
TYPE = bind('OGR_G_GetGeometryName', TEXT, POINTER)
RECORD_COUNT = bind('OGR_L_GetFeatureCount', ctypes.c_int64, POINTER, INTEGER)


def profile(path):
    """Count every readable geometry in every advertised layer, without intersection or reprojection."""
    with ZipFile(path) as archive:
        database, = [name for name in archive.namelist() if name.endswith('.gdb/')]
    source = OPEN(f'/vsizip/{path.resolve()}/{database.rstrip("/")}'.encode(), 4, None, None, None)
    assert source and COUNT(source) > 0
    layers = {}
    try:
        for index in range(COUNT(source)):
            layer = LAYER(source, index)
            schema = DEFINITION(layer)
            fields = []
            for position in range(FIELD_COUNT(schema)):
                fields.append(FIELD_NAME(FIELD(schema, position)).decode())
            kinds = Counter()
            while feature := NEXT(layer):
                geometry = GEOMETRY(feature)
                kinds[TYPE(geometry).decode() if geometry else 'no geometry'] += 1
                DESTROY(feature)
            assert sum(kinds.values()) == RECORD_COUNT(layer, 1) > 0
            layers[NAME(layer).decode()] = dict(fields=fields, geometries=kinds)
    finally:
        CLOSE(source)
    return dict(sha256=digest(path.read_bytes()), layers=layers)


def run(label):
    """Record the profile in the source manifest, linked to its complete original."""
    directory = SNAPSHOTS / label / ROW
    profiles = {}
    for path in sorted(directory.glob('*.zip')):
        profiles[path.name] = profile(path)
    assert len(profiles) == 3
    save_json(directory / PROFILE, profiles)
    manifest = json.loads((directory / 'manifest.json').read_text())
    manifest['files'][PROFILE] = digest((directory / PROFILE).read_bytes())
    save_json(directory / 'manifest.json', manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot')
    run(parser.parse_args().snapshot)
