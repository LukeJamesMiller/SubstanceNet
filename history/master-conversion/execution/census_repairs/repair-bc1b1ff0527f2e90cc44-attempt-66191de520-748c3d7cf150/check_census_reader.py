import tempfile
import unittest
import zipfile
from pathlib import Path

import fiona

from substancenet_census_readers import archive_profile


class RefuseReads:
    def available(self):
        return 0


class GeodatabaseCheck(unittest.TestCase):
    def test_nested_zip_and_unfinished_work(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            database = root / 'source.gdb'
            schema = {'geometry': 'Point', 'properties': {'CoC_ID': 'str:12', 'Flag': 'int32'}}
            with fiona.open(database, 'w', driver='OpenFileGDB', layer='Boundaries',
                            schema=schema, crs='EPSG:4326') as layer:
                layer.write({'geometry': {'type': 'Point', 'coordinates': (1, 2)},
                             'properties': {'CoC_ID': '001', 'Flag': None}})
            path = root / 'boundaries.zip'
            with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
                for file in database.iterdir():
                    archive.write(file, 'nested/source.gdb/' + file.name)
            asset = {'path': str(path), 'format': 'zip', 'asset_id': 'fixture'}
            options = {'workspace': temporary}
            profile = archive_profile(path, asset, options)
            self.assertTrue(profile['schema_complete'])
            self.assertEqual(profile['bytes_read'], profile['member_uncompressed_bytes'])
            table, = profile['member_profiles']
            self.assertEqual(table['label'], 'nested/source.gdb#Boundaries')
            self.assertEqual([field['name'] for field in table['fields']], ['CoC_ID', 'Flag'])
            self.assertEqual(table['native_structure']['geometry_type'], 'Point')
            self.assertIsNone(table['row_count'])
            pending = archive_profile(path, asset, options, budget=RefuseReads())
            self.assertFalse(pending['schema_complete'])
            self.assertTrue(pending['complete_member_inventory'])
            self.assertEqual(pending['pending_members'][0]['kind'], 'resource')
            self.assertFalse(pending['member_profiles'])
            with self.assertRaises(InterruptedError):
                archive_profile(path, asset, options, cancelled=lambda: True)


if __name__ == '__main__':
    unittest.main()
