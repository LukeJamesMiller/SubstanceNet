"""Exercise native XLS and zipped FileGDB conversion without the private catalog."""
import hashlib
import importlib.util
from pathlib import Path
from struct import pack
import subprocess
import sys
import tempfile
import unittest
import zipfile

from substancenet_master_data import MasterDataError, RECORD_ORDINAL_COLUMN
from substancenet_master_native_layers import convert, GEOMETRY_COLUMN

try:
    import pyarrow.parquet as parquet
except ImportError:
    parquet = None


def biff8_sheet():
    # Raw BIFF8 substreams with one absent row and one cached formula.
    def record(op, payload=b''):
        return pack('<HH', op, len(payload)) + payload

    def start(kind):
        return record(0x0809, pack('<HHHHII', 0x0600, kind, 0x0DBB, 0x07CC, 0x41, 0x06))

    def bounds(offset):
        return record(0x0085, pack('<IBBBB', offset, 0, 0, 4, 0) + b'Data')

    def text(row, value):
        return record(0x0204, pack('<HHHHB', row, 0, 0, len(value), 0) + value)

    eof = record(0xA)
    header = start(5) + record(0xe0, bytes(20))
    formula = pack('<HHHdHIHBBB', 2, 1, 0, 4.0, 0, 0, 3, 0x1e, 4, 0)
    workbook = (header + bounds(len(header + bounds(0) + eof)) + eof + start(0x10) +
                text(0, b'Heading') + text(2, b'005') + record(6, formula) + text(3, b'Note') + eof)
    return workbook, formula


CREATE_GDB = """
from osgeo import ogr, osr, gdal
import sys
gdal.UseExceptions()
ogr.UseExceptions()
crs = osr.SpatialReference()
crs.ImportFromEPSG(4269)
db = ogr.GetDriverByName('OpenFileGDB').CreateDataSource(sys.argv[1])
layer = db.CreateLayer('FY24_CoC_National_Bnd', crs, ogr.wkbMultiPolygon)
attr = ogr.FieldDefn('CODE', ogr.OFTString)
attr.SetWidth(255)
layer.CreateField(attr)
layer.CreateField(ogr.FieldDefn('VALUE', ogr.OFTReal))
for fid in (2, 5):
    f = ogr.Feature(layer.GetLayerDefn())
    f.SetFID(fid)
    f.SetField(0, '005')
    if fid == 2:
        f.SetField(1, 3.25)
    f.SetGeometry(ogr.CreateGeometryFromWkt('MULTIPOLYGON (((-95 39,-95 40,-94 39,-95 39)))'))
    layer.CreateFeature(f)
layer = db = None
print(crs.ExportToWkt())
"""


@unittest.skipIf(parquet is None, 'Parquet checks require pyarrow')
class NativeLayers(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.path = self.work / 'restored-input'

    def descriptor(self, fields, **reader):
        return dict(artifact=dict(path=str(self.path), sha256=hashlib.sha256(self.path.read_bytes()).hexdigest()),
                    reader=dict(format='native_extra', batch_rows=1, batch_bytes=4096, **reader),
                    fields=[dict(native_name=k, master_column=k, data_type=t) for k, t in fields])

    @unittest.skipUnless(importlib.util.find_spec('xlrd'), 'BIFF8 checks require xlrd')
    def test_standalone_biff8_coordinates_and_types(self):
        payload, formula = biff8_sheet()
        self.path.write_bytes(payload)
        desc = self.descriptor([('A', ''), ('B', '')], kind='xls', sheet='Data', expected_rows=4)
        result = convert(desc, self.work)
        rows = parquet.read_table(self.work / result['filename']).to_pylist()
        self.assertEqual(result['ordinal_runs'], [[1, 4]])
        self.assertEqual([row[RECORD_ORDINAL_COLUMN] for row in rows], [1, 2, 3, 4])
        self.assertEqual([r['A']['text'] if r['A'] else None for r in rows], ['Heading', None, '005', 'Note'])
        self.assertEqual(rows[2]['B']['biff8_formula_payload'], formula)
        self.assertEqual(rows[2]['B']['number'], 4)
        desc['reader']['expected_rows'] = 3
        with self.assertRaisesRegex(MasterDataError, 'rectangle'):
            convert(desc, self.work)
        desc['artifact']['sha256'] = '0' * 64
        with self.assertRaisesRegex(MasterDataError, 'SHA-256'):
            convert(desc, self.work)

    def test_filegdb_native_fids_crs_and_attribute_types(self):
        python = sys.executable if importlib.util.find_spec('osgeo') else '/usr/bin/python3'
        if not Path(python).exists() or subprocess.call([python, '-I', '-B', '-c',
                "from osgeo import ogr; assert ogr.GetDriverByName('OpenFileGDB').TestCapability(ogr.ODrCCreateDataSource)"],
                stderr=subprocess.DEVNULL):
            self.skipTest('Fixture creation requires the writable OpenFileGDB driver')
        gdb = self.work / 'input.gdb'
        crs = subprocess.check_output([python, '-I', '-B', '-c', CREATE_GDB, str(gdb)], text=True).strip()
        member = 'outer/inner/input.gdb'
        with zipfile.ZipFile(self.path, 'w', zipfile.ZIP_DEFLATED) as archive:
            for file in gdb.iterdir():
                archive.write(file, member + '/' + file.name)
        desc = self.descriptor([('CODE', 'str:255'), ('VALUE', 'float')], kind='filegdb',
                               zip_member=member, layer='FY24_CoC_National_Bnd', crs_wkt=crs)
        result = convert(desc, self.work)
        data = parquet.read_table(self.work / result['filename'])
        self.assertEqual(result['ordinal_runs'], [[2, 2], [5, 5]])
        self.assertEqual(data.column(RECORD_ORDINAL_COLUMN).to_pylist(), [2, 5])
        self.assertEqual(data.column('VALUE').to_pylist(), [3.25, None])
        self.assertEqual(data.column('CODE').to_pylist(), ['005', '005'])
        self.assertEqual(data.column(GEOMETRY_COLUMN)[0].as_py()[:5], pack('<BI', 1, 6))
        self.assertIn(b'4269', data.schema.metadata[b'crs_wkt'])
        desc['fields'][1]['data_type'] = 'str:255'
        with self.assertRaisesRegex(MasterDataError, 'census type'):
            convert(desc, self.work)
        desc['reader']['crs_wkt'] = 'invalid'
        with self.assertRaisesRegex(MasterDataError, 'GDAL'):
            convert(desc, self.work)
        desc['reader']['zip_member'] = 'outer/input.gdb'
        with self.assertRaisesRegex(MasterDataError, 'components'):
            convert(desc, self.work)
