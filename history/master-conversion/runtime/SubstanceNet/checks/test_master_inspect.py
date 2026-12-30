"""Offline previews and rejection of links or malformed member selectors."""
import gzip
import importlib.util
import io
import json
import shutil
import sqlite3
import subprocess
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from substancenet_master_inspect import InspectionError, inspect_source, MAX_RESULT


class Inspection(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.path = self.root/'cached-input'

    def preview(self, data, **kwargs):
        self.path.write_bytes(data)
        return inspect_source(self.path, **kwargs)

    def test_nested_tar_gz_and_zip_are_read_without_writing(self):
        inner = io.BytesIO()
        with zipfile.ZipFile(inner, 'w') as z:
            z.writestr('US.txt', b'FIPS|Value\n01001|0\n')
        info = tarfile.TarInfo('data.zip')
        info.size = inner.tell()
        inner.seek(0)
        with tarfile.open(self.path, 'w:gz') as t:
            t.addfile(info, inner)
            link = tarfile.TarInfo('bad')
            link.type = tarfile.SYMTYPE
            link.linkname = 'data.zip'
            t.addfile(link)
        self.assertEqual(inspect_source(self.path)['compression'], 'gzip')
        r = inspect_source(self.path, member='data.zip!US.txt')
        self.assertEqual((r['format'], r['records'][1]), ('delimited', ['01001', '0']))
        with self.assertRaises(InspectionError):
            inspect_source(self.path, member='bad')
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_bad_member_names_and_limits(self):
        for name in ('../secret', '/tmp/a', r'a\b', 'C:/a', 'a/./b', 'a!../b', 'a!a!a!a!a!a'):
            with self.assertRaises(InspectionError):
                inspect_source(self.path, member=name)
        for n in (0, 21, '5', True):
            with self.assertRaises(InspectionError):
                inspect_source(self.path, limit=n)

    def test_redaction_bound_and_metadata(self):
        value = self.preview(b'{"api_key":"private","file":"https://example.net/?abc=123","x":true}')
        self.assertEqual(value['format'], 'json')
        self.assertNotIn('private', str(value))
        self.assertNotIn('abc=123', str(value))
        self.assertEqual(self.preview(b'{"id":"001"}\n{"id":"002"}')['format'], 'jsonl')
        rows = gzip.compress(b'key\tvalue\n01\tA\n')
        self.assertEqual(self.preview(rows)['records'][1][0], '01')
        self.assertLessEqual(len(json.dumps(self.preview(b'x'*800000))), MAX_RESULT)
        climate = b'01001021895'+b'  44.00'*12+b'   \n'
        self.assertEqual(self.preview(climate)['records'][0][:4], ['01', '001', '02', '1895'])

    def test_xml_and_sqlite(self):
        self.assertEqual(self.preview(b'<record><region id="001"/></record>')['elements'][1]['tag'], 'region')
        with self.assertRaises(InspectionError):
            self.preview(b'<!DOCTYPE record><record/>')
        self.path.unlink()
        db = sqlite3.connect(self.path)
        db.execute('CREATE TABLE sample (id TEXT)')
        db.close()
        self.assertEqual(inspect_source(self.path)['objects'], [['sample', 'table']])

    @unittest.skipUnless(importlib.util.find_spec('pyarrow'), 'requires pyarrow')
    def test_parquet(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        pq.write_table(pa.table({'id': ['001']}), self.path)
        self.assertEqual(inspect_source(self.path)['columns'], [['id', 'string']])

    @unittest.skipUnless(importlib.util.find_spec('openpyxl'), 'requires openpyxl')
    def test_xlsx(self):
        import openpyxl
        book = openpyxl.Workbook()
        book.active.append(['001', 'A'])
        book.save(self.path)
        book.close()
        self.assertEqual(inspect_source(self.path)['sheets'][0]['records'][0], ['001', 'A'])

    @unittest.skipUnless(importlib.util.find_spec('pypdf'), 'requires pypdf')
    def test_pdf(self):
        import pypdf
        doc = pypdf.PdfWriter()
        doc.add_blank_page(width=100, height=100)
        doc.write(str(self.path))
        self.assertEqual(inspect_source(self.path)['pages'], [{'page': 1, 'text': ''}])

    @unittest.skipUnless(shutil.which('ogrinfo') and shutil.which('ogr2ogr'), 'requires GDAL')
    def test_zip_filegdb(self):
        source = self.root/'feature.geojson'
        source.write_text('{"type":"Feature","geometry":{"type":"Point","coordinates":[1,2]},"properties":{"id":"001"}}')
        gdb = self.root/'sample.gdb'
        subprocess.run(['ogr2ogr','-f','OpenFileGDB',str(gdb),str(source)], check=True)
        with zipfile.ZipFile(self.path, 'w') as archive:
            for file in gdb.iterdir():
                archive.write(file, 'extra/sample.gdb/'+file.name)
        self.assertEqual(inspect_source(self.path)['geodatabases'], ['extra/sample.gdb'])
        self.assertEqual(inspect_source(self.path,member='extra/sample.gdb')['format'], 'OpenFileGDB')
