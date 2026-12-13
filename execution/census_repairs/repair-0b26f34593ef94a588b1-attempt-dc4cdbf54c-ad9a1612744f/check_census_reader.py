import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from substancenet_census_measurements import PROBE_PROGRAM, _prediction

PYTHON = '/home/substancenet/substancenet-parquet/bin/python'


class NestedWorkbookTest(unittest.TestCase):
    def test_selects_exact_embedded_sheet_and_preserves_cells(self):
        ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
        rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'outer.zip'
            workbook = io.BytesIO()
            with zipfile.ZipFile(workbook, 'w') as inner:
                inner.writestr('xl/workbook.xml', f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Wrong" r:id="a"/><sheet name="County Inflow" r:id="b"/></sheets></workbook>')
                inner.writestr('xl/_rels/workbook.xml.rels', '<Relationships><Relationship Id="a" Target="wrong.xml"/><Relationship Id="b" Target="worksheets/right.xml"/></Relationships>')
                row = '<row r="7"><c r="A7"><f>1-1</f><v>0</v></c><c r="C7" t="inlineStr"><is><t>Suppressed</t></is></c></row>'
                inner.writestr('xl/worksheets/right.xml', f'<worksheet xmlns="{ns}"><sheetData>{row}{row}</sheetData></worksheet>')
            with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as outer:
                outer.writestr('book.xlsx', workbook.getvalue())
            request = dict(path=str(path), container='zip', member='book.xlsx', json_container='book.xlsx#County Inflow', format='xlsx', directory=directory, max_bytes=16384, max_records=1, field_names=['count', 'blank', 'status'])
            def probe(**changes):
                return subprocess.run([PYTHON, '-c', PROBE_PROGRAM, json.dumps(dict(request, **changes))], capture_output=True, text=True, timeout=15)
            result = probe()
            self.assertEqual(result.returncode, 0, result.stderr)
            sample = json.loads(result.stdout)
            self.assertEqual(sample['sample_rows'], 1)
            self.assertFalse(sample['complete_input'])
            self.assertEqual(sample['source_field_names'], ['__native_worksheet_row_number', 'count', 'blank', 'status'])
            self.assertLessEqual(sample['sample_input_bytes'], request['max_bytes'])
            cells = subprocess.check_output([PYTHON, '-c', 'import json,sys,pyarrow.parquet as p; print(json.dumps(list(p.read_table(sys.argv[1]).to_pylist()[0].values())))', str(Path(directory) / 'sample.parquet')], text=True, timeout=15)
            number, count, blank, suppression = json.loads(cells)
            self.assertEqual((number, json.loads(count), blank, suppression), ('7', {'native_type': 'n', 'native_value': '0', 'formula': '1-1'}, '', 'Suppressed'))
            self.assertIn('No complete native record fits', probe(max_bytes=16).stderr)
            self.assertIn('Verified worksheet name was not found', probe(json_container='book.xlsx#Absent').stderr)
            complete = probe(max_records=3)
            self.assertEqual(complete.returncode, 0, complete.stderr)
            full = json.loads(complete.stdout)
            self.assertTrue(full['complete_input'])
            self.assertEqual(full['sample_rows'], 2)
            from substancenet_census_measurements import JOB_VERSION
            from substancenet_census_worker_measurement import run_group_job
            table = dict(table_id='table', asset_id='asset', row=57)
            measured = dict(full, table_id='table', measurement_id='sample')
            prediction = _prediction(table, [measured])
            self.assertEqual(prediction['evidence_label'], 'Measured')
            receipt = Path(directory) / 'receipt.json'
            receipt.write_text(json.dumps(dict(plan_fingerprint='fixture', state='complete', complete=True, measurements=[measured], predictions=[prediction])))
            job = Path(directory) / 'job.json'
            job.write_text(json.dumps(dict(version=JOB_VERSION, receipt_path=str(receipt), work_id='measurement:fixture', input_signature='fixture', group=dict(group_id='fixture', row=57, plan_fingerprint='fixture'))))
            outcome = run_group_job(job, run_probe=lambda *args: self.fail('Completed sample must not be repeated'))
            self.assertTrue(outcome['complete'])
            self.assertTrue(outcome['reused_completed'])


if __name__ == '__main__':
    unittest.main()
