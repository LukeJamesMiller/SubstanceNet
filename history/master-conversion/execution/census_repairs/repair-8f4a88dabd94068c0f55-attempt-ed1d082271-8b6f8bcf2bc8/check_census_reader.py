import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

import substancenet_census_measurements as m


class WorkbookAllowanceTest(unittest.TestCase):
    def test_embedded_workbook_staging_and_xml_have_distinct_costs(self):
        ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
        rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        workbook = io.BytesIO()
        with zipfile.ZipFile(workbook, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('xl/_rels/workbook.xml.rels', '<Relationships><Relationship Id="r1" Target="worksheets/s.xml"/></Relationships>')
            z.writestr('xl/workbook.xml', f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Data" r:id="r1"/></sheets></workbook>')
            z.writestr('xl/worksheets/s.xml', f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c r="A1"><v>0</v></c></row></sheetData></worksheet>')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'outer.zip'
            with zipfile.ZipFile(path, 'w') as z:
                z.writestr('book.xlsx', workbook.getvalue())
            locator = dict(path=str(path), container='zip', format='xlsx', member='book.xlsx', sheet='Data')
            size = len(workbook.getvalue())
            table = dict(locator=locator, decoded_size_bytes=size, table_id='data', asset_id='book', row=43)

            def probe(limit):
                request = dict(locator, max_bytes=limit, max_records=10, directory=tmp, field_names=['value'])
                return subprocess.run([sys.executable, '-B', '-c', m.PROBE_PROGRAM, json.dumps(request)],
                                      capture_output=True, text=True, timeout=20,
                                      env={**os.environ, 'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'})

            old = probe(size + 1)
            self.assertNotEqual(old.returncode, 0)
            self.assertIn('No complete native record fits', old.stderr)
            limit = m._sample_byte_limit(table, 16384)
            self.assertEqual(limit, 16384)
            fixed = probe(limit)
            self.assertEqual(fixed.returncode, 0, fixed.stderr)
            sample = json.loads(fixed.stdout)
            self.assertEqual(sample['source_field_names'], ['__native_worksheet_row_number', 'value'])
            self.assertEqual(sample['sample_rows'], 1)
            self.assertTrue(sample['complete_input'])
            self.assertLessEqual(sample['sample_input_bytes'], limit)
            self.assertGreater(sample['sample_input_bytes'], size + 1)
            sample.update(pass_ignored=None, table_id='data', measurement_id='one')
            sample['pass'] = 'primary'
            self.assertEqual(m._prediction(table, [sample])['evidence_label'], 'Measured')
            self.assertIsNone(m._next_group_pass({}, {'measurements': [sample]}))


if __name__ == '__main__':
    unittest.main()
