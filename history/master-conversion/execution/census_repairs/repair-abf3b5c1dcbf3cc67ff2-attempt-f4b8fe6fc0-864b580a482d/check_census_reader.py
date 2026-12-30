import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from substancenet_census_measurements import PROBE_PROGRAM, _next_group_pass


class WorkbookMeasurement(unittest.TestCase):
    def test_structured_table_is_not_the_whole_worksheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'crosswalk.xlsx'
            ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
            rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
            rows = [(1, ['ID', 'Name']), (2, ['001', 'Zero']),
                    (3, ['002', 'Suppressed']), (5, ['Legend'])]
            sheet = ''.join(f'<row r="{i}">' + ''.join(
                f'<c r="{col}{i}" t="inlineStr"><is><t>{value}</t></is></c>'
                for col, value in zip('AB', values)) + '</row>' for i, values in rows)
            parts = {
                'xl/workbook.xml': f'<workbook xmlns="{ns}" xmlns:r="{rel}"><sheets><sheet name="Crosswalk" r:id="r1"/></sheets></workbook>',
                'xl/_rels/workbook.xml.rels': '<Relationships><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>',
                'xl/worksheets/sheet1.xml': f'<worksheet xmlns="{ns}"><sheetData>{sheet}</sheetData></worksheet>',
                'xl/worksheets/_rels/sheet1.xml.rels': f'<Relationships><Relationship Type="{rel}/table" Target="../tables/table1.xml"/></Relationships>',
                'xl/tables/table1.xml': f'<table xmlns="{ns}" ref="A1:B3"><tableColumns><tableColumn name="ID"/><tableColumn name="Name"/></tableColumns></table>',
            }
            with zipfile.ZipFile(path, 'w') as archive:
                for name, value in parts.items():
                    archive.writestr(name, value)
            request = dict(path=str(path), directory=tmp, format='xlsx', sheet='Crosswalk',
                           field_names=['ID', 'Name'], max_bytes=8192, max_records=1000,
                           native_row_count=2)

            def probe(**changes):
                return json.loads(subprocess.check_output(
                    [sys.executable, '-c', PROBE_PROGRAM, json.dumps(request | changes)]))

            result = probe()
            self.assertTrue(result['complete_input'])
            self.assertEqual(result['sample_rows'], 2)
            self.assertEqual(result['worksheet_table_range'], 'A1:B3')
            self.assertIn('Retained in native workbook', result['worksheet_outside_table'])
            self.assertEqual(result['source_field_names'], ['__native_worksheet_row_number', 'ID', 'Name'])
            import pyarrow.parquet as pq
            self.assertEqual(pq.read_table(Path(tmp) / 'sample.parquet').to_pydict(), {
                'field_000000': ['2', '3'], 'field_000001': ['001', '002'],
                'field_000002': ['Zero', 'Suppressed'],
            })
            self.assertIsNone(_next_group_pass({'table_count': 1}, {'measurements': [result | {'pass': 'primary'}]}))
            self.assertFalse(probe(max_records=1)['complete_input'])
            unmatched = probe(native_row_count=3)
            self.assertIsNone(unmatched['worksheet_table_range'])
            self.assertEqual(unmatched['sample_rows'], 4)


if __name__ == '__main__':
    unittest.main()
