import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from substancenet_census_measurements import PROBE_PROGRAM, _next_group_pass


class JSONMeasurement(unittest.TestCase):
    def test_legacy_document_and_explicit_container(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'reading.json'
            path.write_text('{"period":["2015","2019"],"counties":0}')
            archive = root / 'source.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('input-hashes.json', '{"file.zip":"digest"}')
            for locator, fields, count, containers in [
                ({'path': str(path), 'json_container': 'reading.json'}, ['$value', 'counties'], 3, ['period', 'period', 'object metadata']),
                ({'path': str(path), 'json_container': 'period'}, ['$value'], 2, None),
                ({'path': str(archive), 'container': 'zip', 'member': 'input-hashes.json', 'json_container': 'input-hashes.json'}, ['file.zip'], 1, ['object metadata']),
            ]:
                with self.subTest(locator=locator):
                    req = dict(locator, field_names=fields, directory=tmp, runtime_directory=str(Path(__file__).resolve().parent), format='json', max_bytes=4096, max_records=10)
                    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
                    result = json.loads(subprocess.check_output([sys.executable, '-c', PROBE_PROGRAM, json.dumps(req)], env=env))
                    self.assertTrue(result['complete_input'])
                    self.assertEqual(result['sample_rows'], count)
                    self.assertEqual(result['source_field_names'], fields + (['__native_json_container'] if containers else []))
                    if containers:
                        import pyarrow.parquet as pq
                        data = pq.read_table(root / 'sample.parquet')
                        self.assertEqual(data.column(len(fields)).to_pylist(), containers)
                        if count == 3:
                            self.assertEqual([json.loads(x) for x in data.column(1).to_pylist()], [dict(present=False, value=None)] * 2 + [dict(present=True, value=0)])
                    self.assertIsNone(_next_group_pass({'table_count': 1}, {'measurements': [dict(result, **{'pass': 'primary'})]}))


if __name__ == '__main__':
    unittest.main()
