import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from substancenet_census_measurements import PROBE_PROGRAM


class NestedWorkbookProbe(unittest.TestCase):
    def test_member_and_exact_sheet(self):
        m = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
        rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        workbook = io.BytesIO()
        with zipfile.ZipFile(workbook, 'w') as z:
            z.writestr('xl/workbook.xml', f'<workbook xmlns="{m}" xmlns:r="{rel}"><sheets><sheet name="Other" r:id="a"/><sheet name="Target" r:id="b"/></sheets></workbook>')
            z.writestr('xl/_rels/workbook.xml.rels', '<Relationships><Relationship Id="a" Target="other.xml"/><Relationship Id="b" Target="target.xml"/></Relationships>')
            # The unrelated sheet need not be opened to measure Target.
            z.writestr('xl/other.xml', 'not parsed')
            z.writestr('xl/target.xml', f'<worksheet xmlns="{m}"><sheetData><row r="2"><c r="A2"><v>0</v></c><c r="B2" t="inlineStr"><is><t>Suppressed</t></is></c></row><row r="3"><c r="A3"><f>1+1</f><v>2</v></c></row></sheetData></worksheet>')
        with tempfile.TemporaryDirectory() as d:
            outer = Path(d) / 'release.zip'
            with zipfile.ZipFile(outer, 'w', compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr('tables/book.xlsx', workbook.getvalue())
            request = dict(path=str(outer), container='zip', member='tables/book.xlsx', format='xlsx', json_container='tables/book.xlsx#Target', directory=d, max_bytes=4096, max_records=10, field_names=['amount', 'status'])
            verify = '''
import json, sys
import pyarrow.parquet as pq
t = pq.read_table(sys.argv[1]).to_pydict()
assert t['field_000000'] == ['2', '3'], t
assert json.loads(t['field_000001'][0])['native_value'] == '0', t
assert json.loads(t['field_000001'][1])['formula'] == '1+1', t
assert t['field_000002'] == ['Suppressed', ''], t
'''
            python = '/home/substancenet/substancenet-parquet/bin/python'
            env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
            def probe(**updates):
                return subprocess.run([python, '-B', '-c', PROBE_PROGRAM, json.dumps(dict(request, **updates))], capture_output=True, text=True, env=env, timeout=20)
            full = probe()
            self.assertEqual(full.returncode, 0, full.stderr)
            evidence = json.loads(full.stdout)
            self.assertEqual(evidence['source_field_names'], ['__native_worksheet_row_number', 'amount', 'status'])
            self.assertEqual(evidence['sample_rows'], 2)
            self.assertTrue(evidence['complete_input'])
            subprocess.run([python, '-B', '-c', verify, str(Path(d) / 'sample.parquet')], check=True, env=env, timeout=20)
            bounded = probe(max_records=1)
            self.assertEqual(bounded.returncode, 0, bounded.stderr)
            self.assertFalse(json.loads(bounded.stdout)['complete_input'])
            missing = probe(json_container='tables/book.xlsx#Missing')
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn('Verified worksheet name was not found', missing.stderr)


if __name__ == '__main__':
    unittest.main()
