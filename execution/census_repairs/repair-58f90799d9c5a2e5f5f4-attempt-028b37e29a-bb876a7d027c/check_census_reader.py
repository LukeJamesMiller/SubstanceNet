import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from substancenet_census_measurements import PROBE_PROGRAM


class DelimitedMeasurementTest(unittest.TestCase):
    def test_unknown_encoding_preserves_bytes_and_sample_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'fixture.csv'
            raw = b'NAME,VALUE\nSan Sebastia\xf1n,0\nPe\xc3\xb1a,\n'
            source.write_bytes(raw)
            request = dict(path=str(source), directory=tmp, format='csv',
                           field_names=['NAME', 'VALUE'], encoding=None,
                           max_bytes=len(raw)+1, max_records=3)
            program = PROBE_PROGRAM + '''
t=pq.read_table(pathlib.Path(r['directory'])/'sample.parquet')
print(json.dumps(t.to_pydict()))
'''
            def run(**changes):
                return subprocess.run([
                    '/home/substancenet/substancenet-parquet/bin/python', '-B',
                    '-c', program, json.dumps(dict(request, **changes))],
                    text=True, capture_output=True, timeout=20,
                    env=dict(os.environ, OPENBLAS_NUM_THREADS='1', ARROW_IO_THREADS='1'))
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            metadata, cells = map(json.loads, result.stdout.splitlines())
            self.assertEqual(metadata['sample_input_bytes'], len(raw))
            self.assertEqual(metadata['source_field_names'], request['field_names'])
            self.assertIn('publisher encoding unverified', metadata['sample_text_encoding'])
            self.assertTrue(metadata['complete_input'])
            self.assertEqual([v.encode('latin-1') for v in cells['field_000000']],
                             [b'San Sebastia\xf1n', b'Pe\xc3\xb1a'])
            self.assertEqual(cells['field_000001'], ['0', ''])
            bounded = run(max_records=1)
            self.assertEqual(bounded.returncode, 0, bounded.stderr)
            self.assertFalse(json.loads(bounded.stdout.splitlines()[0])['complete_input'])
            self.assertIn('UnicodeDecodeError', run(encoding='utf-8-sig').stderr)
            self.assertIn('differs from the recorded complete native schema',
                          run(field_names=['WRONG', 'VALUE']).stderr)


if __name__ == '__main__':
    unittest.main()
