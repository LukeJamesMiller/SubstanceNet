import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from substancenet_census_measurements import PROBE_PROGRAM, _next_group_pass


class LegacyCSVProbe(unittest.TestCase):
    def test_byte_fallback_and_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'native.csv'
            raw = b'name,value\nNi\xf1o,0\n'
            path.write_bytes(raw)
            request = dict(path=str(path), directory=directory, format='csv',
                           field_names=['name', 'value'], encoding='utf-8-sig',
                           delimiter=',', max_bytes=len(raw)+1, max_records=10)
            def probe():
                return json.loads(subprocess.check_output(
                    [sys.executable, '-c', PROBE_PROGRAM, json.dumps(request)],
                    env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'}))
            result = probe()
            self.assertEqual(result['source_field_names'], request['field_names'])
            self.assertEqual(result['sample_rows'], 1)
            self.assertTrue(result['complete_input'])
            self.assertIn('publisher encoding unverified', result['sample_text_encoding_note'])
            import pyarrow.parquet as pq
            cells = next(pq.ParquetFile(Path(directory) / 'sample.parquet').iter_batches()).to_pydict()
            self.assertEqual(list(cells.values()), [['Niño'], ['0']])
            self.assertIsNone(_next_group_pass({}, {'measurements': [dict(result, **{'pass': 'primary'})]}))
            request['max_records'] = 1
            self.assertFalse(probe()['complete_input'])
            self.assertEqual(path.read_bytes(), raw)


if __name__ == '__main__':
    unittest.main()
