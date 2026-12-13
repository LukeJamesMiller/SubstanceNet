import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from substancenet_census_measurements import PROBE_PROGRAM, _completed_group_outputs_current


class CrosswalkProbe(unittest.TestCase):
    def test_glossary_is_not_a_table_row(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'ct_cou_to_cousub_crosswalk.txt'
            body = '"STATEFP\n(INCITS38)"|COUNTYFP|NAME\n09|001|"A|B"\n09||Suppressed\n\nGLOSSARY\nSTATEFP = State code\n'
            path.write_bytes(body.encode('utf-8-sig'))
            fields = ['STATEFP\n(INCITS38)', 'COUNTYFP', 'NAME']
            request = dict(path=str(path), format='txt', directory=directory,
                           max_bytes=4096, max_records=1000, field_names=fields)
            code = PROBE_PROGRAM + '\nassert pq.read_table(pathlib.Path(r["directory"])/"sample.parquet").to_pydict() == {"field_000000":["09","09"], "field_000001":["001",""], "field_000002":["A|B","Suppressed"]}\n'
            def probe():
                return subprocess.run(['/home/substancenet/substancenet-parquet/bin/python', '-c', code, json.dumps(request)],
                                      capture_output=True, text=True, env={**os.environ, 'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1', 'ARROW_NUM_THREADS': '1'}, timeout=20)
            run = probe()
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads(run.stdout)
            self.assertTrue(result['complete_input'])
            self.assertEqual(result['sample_rows'], 2)
            self.assertEqual(result['source_field_names'], fields)
            self.assertEqual(result['sample_input_bytes'], path.stat().st_size)
            self.assertTrue(_completed_group_outputs_current({'complete': True, 'predictions': [result]}))
            path.write_bytes((body + '09|003|unexpected after glossary\n').encode('utf-8-sig'))
            self.assertIn('Unexpected record in native crosswalk glossary', probe().stderr)


if __name__ == '__main__':
    unittest.main()
