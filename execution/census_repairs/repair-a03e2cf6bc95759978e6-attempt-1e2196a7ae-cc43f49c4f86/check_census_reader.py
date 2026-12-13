import ast
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class GeographyProbe(unittest.TestCase):
    def test_pipe_layout_preserves_fields_and_checks_header(self):
        module = ast.parse(Path(__file__).with_name('substancenet_census_measurements.py').read_text())
        program = next(ast.literal_eval(node.value) for node in module.body
                       if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'PROBE_PROGRAM' for t in node.targets))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'national_gcn_2011_2013.txt'
            payload = b'State|Entity Name|Entity Code\n01|"Name | suffix"|00000\n02|Other|\n'
            path.write_bytes(payload)
            names = ['State', 'Entity Name', 'Entity Code']
            request = dict(path=str(path), directory=directory, format='txt', max_bytes=len(payload)+1,
                           max_records=1000, field_names=names, delimiter=None)
            python = '/home/substancenet/substancenet-parquet/bin/python'
            def run():
                return subprocess.run([python, '-c', program, json.dumps(request)], capture_output=True, text=True,
                                      env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'}, timeout=20)
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report['source_field_names'], names)
            self.assertEqual(report['sample_input_bytes'], len(payload))
            self.assertEqual(report['sample_rows'], 2)
            self.assertTrue(report['complete_input'])
            cells = subprocess.check_output([python, '-c', 'import pyarrow.parquet as p, json, sys; print(json.dumps(p.read_table(sys.argv[1]).to_pylist()))', str(Path(directory)/'sample.parquet')], text=True, env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'}, timeout=20)
            self.assertEqual([list(row.values()) for row in json.loads(cells)], [['01', 'Name | suffix', '00000'], ['02', 'Other', '']])
            request['field_names'] = names[::-1]
            rejected = run()
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn('Payload header differs', rejected.stderr)


if __name__ == '__main__':
    unittest.main()
