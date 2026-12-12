import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from substancenet_census_inventory import profile_source
from substancenet_census_worker_dispensing import ARCHIVE


class PackedDispensingTest(unittest.TestCase):
    def test_native_completion_and_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            name = 'state-naloxone-dispensing.json'
            member = 'row_15/' + name
            data = {'data': [{'YEAR': '2024', 'STATE_FIPS': '1', 'rate': 0},
                             {'YEAR': '2024', 'STATE_FIPS': '2', 'rate': None, 'flag': 'suppressed'}],
                    'columns': [{'name': 'rate', 'unit': 'per 100 persons'}], 'annotations': []}
            body = json.dumps(data).encode()
            sha = hashlib.sha256(body).hexdigest()
            sidecar = name + '.sidecar.json'
            (root / sidecar).write_text(json.dumps({'file_name': name, 'sha256': sha,
                'packed_original': {'archive': ARCHIVE, 'member': member, 'sha256': sha}}))

            def run():
                assets = [dict(path=p, asset_id=p, product_id='product', evidence_reference=p,
                               format='json', role=role, local_path=local, acquired=True,
                               sha256=sha if local is None else None, size_bytes=len(body) if local is None else None,
                               evidence=[sidecar], metadata={})
                          for p, role, local in [(name, 'original', None), (sidecar, 'metadata', str(root / sidecar))]]
                return profile_source(root, 'fixture', {'row': 15, 'assets': assets}, root / 'work',
                                      {'sample_rows': 1}, None, None)

            self.assertFalse(run()['evidence_completion']['complete'])
            with ZipFile(root / ARCHIVE, 'w') as archive:
                archive.writestr(member, body)
            result = run()
            self.assertTrue(result['evidence_completion']['complete'], result['issues'])
            table = next(t for t in result['tables'] if t['name'] == 'data')
            self.assertEqual(table['row_count'], 2)
            self.assertEqual(table['archive_member'], member)
            self.assertFalse(table['sampling']['complete_field_statistics'])
            schema = next(s for s in result['schemas'] if s['schema_id'] == table['schema_id'])
            self.assertEqual({f['name'] for f in schema['fields']}, {'YEAR', 'STATE_FIPS', 'rate', 'flag'})
            self.assertIn('annotations', {f['name'] for f in result['fields']})
            self.assertEqual(run()['metrics']['artifact_profiles_reused'], 1)
            with ZipFile(root / ARCHIVE, 'w') as archive:
                archive.writestr('wrong.json', body)
            self.assertFalse(run()['evidence_completion']['complete'])


if __name__ == '__main__':
    unittest.main()
