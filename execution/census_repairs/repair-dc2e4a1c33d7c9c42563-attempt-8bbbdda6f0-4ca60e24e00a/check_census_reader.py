import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from substancenet_census_measurements import PROBE_PROGRAM, _next_group_pass, _prediction


class OrderedJSONMeasurement(unittest.TestCase):
    def test_refinement_preserves_position_and_reuses_primary(self):
        primary = {'pass': 'primary', 'chunk_statistics': [
            {'payload_bytes_per_record': 90}, {'payload_bytes_per_record': 118}]}
        receipt = {'measurements': [primary]}
        self.assertEqual(_next_group_pass({}, receipt), 'refinement')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'documentation.json'
            path.write_text(json.dumps([[0, None], [0], ['suppressed', False]]))
            fields = ['position_1', 'position_2']
            request = dict(path=str(path), directory=directory, format='json',
                           json_container='records', field_names=fields, max_bytes=1024,
                           max_records=10, runtime_directory=str(Path(__file__).resolve().parent))
            verify = '''
import pyarrow.parquet as pq
cells = pq.ParquetFile(pathlib.Path(r['directory'])/'sample.parquet').read(use_threads=False).to_pydict()
assert [json.loads(v) for v in cells['field_000000']] == [
 {'present': True, 'value': 0}, {'present': True, 'value': 0},
 {'present': True, 'value': 'suppressed'}]
assert [json.loads(v) for v in cells['field_000001']] == [
 {'present': True, 'value': None}, {'present': False, 'value': None},
 {'present': True, 'value': False}]
'''
            command = ['/home/substancenet/substancenet-parquet/bin/python', '-B', '-c']
            result = json.loads(subprocess.check_output(command + [PROBE_PROGRAM + verify, json.dumps(request)]))
            self.assertTrue(result['complete_input'])
            self.assertEqual(result['source_field_names'], fields)
            self.assertEqual(result['sample_rows'], 3)
            self.assertEqual(result['native_json_record_kinds'], ['ordered array'])
            table = dict(table_id='refined', asset_id='asset', row=49)
            receipt['measurements'].append(dict(result, pass_='refinement', **{
                'pass': 'refinement', 'table_id': 'refined', 'measurement_id': 'sample'}))
            self.assertEqual(_prediction(table, receipt['measurements'][1:])['evidence_label'], 'Measured')
            self.assertIsNone(_next_group_pass({}, receipt))
            bounded = json.loads(subprocess.check_output(command + [PROBE_PROGRAM, json.dumps(dict(request, max_records=1))]))
            self.assertFalse(bounded['complete_input'])
            self.assertEqual(bounded['sample_rows'], 1)


if __name__ == '__main__':
    unittest.main()
