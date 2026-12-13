import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pyarrow.parquet as pq
from substancenet_census_measurements import PROBE_PROGRAM, build_plan


class LayoutCheck(unittest.TestCase):
    def test_measurement_layouts(self):
        cases = [
            (1, 'national_gcn_2025.txt', 'A|B\n001|0\n', ['A', 'B'], ['001', '0'], []),
            (33, 'sahie_2024.txt', 'Filename: sample\n"unclosed prose\nA|B|\n001|0|\n', ['A','B',''], ['001','0',''], []),
            (42, 'islandareas.txt', 'Survey,FIPS\nCode,Code\n\n001,0\n', ['Code','Code'], ['001','0'], []),
            (61, 'county-to-climdivs.txt', 'Preamble\nA B\n001  0\n', ['A','B'], ['001','0'], []),
            (37, 'est24all.txt', '001    0\n', ['A','B'], None, []),
            (46, 'asr.txt', '001    0\n', ['A','B'], None, []),
            (2, 'co-est2020.csv', 'A,B,C\n001,0,2\n', ['A','B'], None, ['co-est2020-dictionary.json']),
            (45, 'allstates_weekly_county_2020_2021.csv', 'A,B,C\n001,0,2\n', ['A','B'], None, ['release.variables.json']),
            (45, 'allstates_weekly_county_2020_2021.csv.sidecar.json', '{}', ['A'], None, []),
        ]
        for row, name, text, fields, expected, evidence in cases:
            with self.subTest(row=row, name=name), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / name
                path.write_text(text)
                source = {'row': row, 'assets': [{'asset_id': 'a', 'local_path': str(path), 'size_bytes': len(text)}],
                          'schemas': [{'schema_id': 's', 'fields': fields}],
                          'tables': [{'table_id': 't', 'asset_id': 'a', 'schema_id': 's', 'size_bytes': len(text),
                                      'label': name + ('#offense_detail' if row == 46 else ''), 'evidence': evidence}]}
                plan = build_plan([source], {})
                if expected is None:
                    self.assertFalse(plan['groups'])
                    retained, = plan['native_retained']
                    self.assertEqual((retained['table_id'], retained['schema_id'], retained['encoding_estimate']), ('t', 's', 'Unknown'))
                    continue
                group, = plan['groups']
                table, = group['tables']
                self.assertEqual(build_plan([source], {})['groups'][0]['plan_fingerprint'], group['plan_fingerprint'])
                request = dict(table['locator'], directory=directory, max_bytes=1024, max_records=5, field_names=fields)
                command = [sys.executable, '-c', PROBE_PROGRAM]
                result = json.loads(subprocess.check_output(command + [json.dumps(request)], text=True))
                self.assertEqual(result['source_field_names'], fields)
                self.assertTrue(result['complete_input'])
                self.assertEqual(list(pq.read_table(Path(directory) / 'sample.parquet').to_pylist()[0].values()), expected)
                if row == 33:
                    request['field_names'] = ['A','wrong','']
                    failure = subprocess.run(command + [json.dumps(request)], capture_output=True, text=True)
                    self.assertNotEqual(failure.returncode, 0)
                    self.assertIn('Payload header differs', failure.stderr)


if __name__ == '__main__':
    unittest.main()
