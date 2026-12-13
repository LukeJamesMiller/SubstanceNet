import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

import pyarrow.parquet as pq
from substancenet_census_measurements import PROBE_PROGRAM, _next_group_pass


class EmbeddedHeaderTest(unittest.TestCase):
    def test_exact_schema_cells_and_resume(self):
        for member, fields, prefix, record, cells in [
            ('sahie_2023.csv', ['year','version','statefips','countyfips',''],
             'Filename: sahie_2023.csv\n"Plain text dictionary\n',
             '2023, ,01,000,\n', ['2023',' ','01','000','']),
            ('co2025a.txt', ['Date','Code','Code','Bldgs',''],
             'Survey,FIPS,FIPS,1-unit,\n', ' \n2025,01,001,0,\n',
             ['2025','01','001','0','']),
        ]:
            with self.subTest(member=member), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'input.zip'
                body = prefix + ','.join(fields) + '\n' + record
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr(member, body)
                request = dict(directory=directory, path=str(path), container='zip', member=member,
                               format=member.rsplit('.',1)[1], field_names=fields,
                               max_bytes=len(body)+1, max_records=5)
                command = [sys.executable,'-c',PROBE_PROGRAM]
                sample = json.loads(subprocess.check_output(command+[json.dumps(request)]))
                self.assertEqual(sample['source_field_names'], fields)
                self.assertEqual(sample['sample_rows'],1)
                self.assertEqual(sample['sample_input_bytes'],len(body))
                self.assertTrue(sample['complete_input'])
                tables = [pq.read_table(p) for p in Path(directory).glob('*.parquet')]
                self.assertTrue(any(t.num_rows == 1 and [c[0].as_py() for c in t.columns] == cells for t in tables))
                self.assertIsNone(_next_group_pass({}, {'measurements':[dict(sample, **{'pass':'primary'})]}))
                request['field_names'] = fields[:-1]+['wrong']
                failure = subprocess.run(command+[json.dumps(request)], capture_output=True, text=True)
                self.assertNotEqual(failure.returncode,0)
                self.assertIn('Payload header differs',failure.stderr)


if __name__ == '__main__':
    unittest.main()
