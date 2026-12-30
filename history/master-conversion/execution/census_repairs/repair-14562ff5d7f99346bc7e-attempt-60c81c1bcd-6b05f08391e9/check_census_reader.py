import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from substancenet_census_measurements import PROBE_PROGRAM


class ChasMeasurementTest(unittest.TestCase):
    def test_unknown_encoding_zip_member(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sample.zip'
            fields = ['name', 'estimate', 'margin']
            payload = b'name,estimate,margin\r\n"Pe\xf1a, County",0,\r\nMontr\xc3\xa9al,*,2\r\n'
            member = '050/Table9.csv'
            with ZipFile(path, 'w') as archive:
                archive.writestr(member, payload)
            request = dict(path=str(path), container='zip', member=member, format='csv',
                           directory=directory, field_names=fields, encoding=None,
                           max_bytes=len(payload)+1, max_records=10)
            verify = "\nprint(json.dumps(pq.read_table(pathlib.Path(r['directory'])/'sample.parquet').to_pydict()))"
            cmd = ['/home/substancenet/substancenet-parquet/bin/python', '-c', PROBE_PROGRAM+verify]
            result, values = map(json.loads, subprocess.check_output(cmd+[json.dumps(request)], text=True).splitlines())
            self.assertEqual(result['source_field_names'], fields)
            self.assertEqual(result['sample_input_bytes'], len(payload))
            self.assertEqual(result['sample_rows'], 2)
            self.assertTrue(result['complete_input'])
            self.assertEqual(result['latin1_projected_lines'], 1)
            self.assertIn('publisher encoding unverified', result['text_projection_note'])
            self.assertEqual(list(values.values()), [['Peña, County', 'Montréal'], ['0', '*'], ['', '2']])
            request['max_records'] = 1
            result = json.loads(subprocess.check_output(cmd[:2]+[PROBE_PROGRAM, json.dumps(request)], text=True))
            self.assertFalse(result['complete_input'])
            self.assertLess(result['sample_input_bytes'], len(payload))


if __name__ == '__main__':
    unittest.main()
