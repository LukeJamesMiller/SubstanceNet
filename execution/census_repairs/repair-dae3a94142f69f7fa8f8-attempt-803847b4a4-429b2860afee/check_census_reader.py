import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from substancenet_census_measurements import PROBE_PROGRAM

PYTHON = '/home/substancenet/substancenet-parquet/bin/python'


class ProbeWidths(unittest.TestCase):
    def run_probe(self, root, path, fields, **extra):
        request = dict(path=str(path), field_names=fields, directory=str(root),
                       format='csv', max_records=1000, max_bytes=2048, **extra)
        return subprocess.run([PYTHON, '-c', PROBE_PROGRAM, json.dumps(request)],
                              capture_output=True, text=True, timeout=20,
                              env={**os.environ, 'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'})

    def test_bea_footer_is_not_a_record(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fields = 'GeoFIPS,GeoName,Region,TableName,LineCode,IndustryClassification,Description,Unit,2022'.split(',')
            path = root / 'CAINC35.zip'
            member = 'CAINC35_WA_1969_2022.csv'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(member, ','.join(fields) + '\n001,Name,,CAINC35,1,,Description,Dollars,(D)\n\nNote: See the included footnote file.\nFooter\n' + 'x'*3000)
            result = self.run_probe(root, path, fields, container='zip', member=member)
            self.assertEqual(result.returncode, 0, result.stderr)
            sample = json.loads(result.stdout)
            self.assertEqual(sample['source_field_names'], fields)
            self.assertEqual(sample['sample_rows'], 1)
            self.assertFalse(sample['complete_input'])
            self.assertLess(sample['sample_input_bytes'], 2048)

    def test_hrsa_trailing_absence_is_not_blank(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'Health_Center_Service_Delivery_and_LookAlike_Sites.csv'
            fields = ['Site', 'Data Warehouse Record Create Date', '']
            content = ','.join(fields) + '\n001,11/16/2025\n002,11/17/2025,\n'
            path.write_text(content)
            result = self.run_probe(root, path, fields)
            self.assertEqual(result.returncode, 0, result.stderr)
            sample = json.loads(result.stdout)
            self.assertEqual(sample['source_field_names'], fields)
            self.assertEqual(sample['sample_rows'], 2)
            self.assertTrue(sample['complete_input'])
            readback = subprocess.check_output([PYTHON, '-c', 'import json,sys; import pyarrow.parquet as pq; print(json.dumps(pq.read_table(sys.argv[1]).to_pylist()))', str(root/'sample.parquet')], text=True)
            self.assertEqual([list(row.values()) for row in json.loads(readback)],
                             [['001', '11/16/2025', None], ['002', '11/17/2025', '']])
            path = root / 'unrelated.csv'
            path.write_text(content)
            result = self.run_probe(root, path, fields)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Native row width differs', result.stderr)


if __name__ == '__main__':
    unittest.main()
