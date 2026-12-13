import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from substancenet_census_measurements import PROBE_PROGRAM, _next_group_pass

PYTHON = '/home/substancenet/substancenet-parquet/bin/python'


class TextMeasurementTest(unittest.TestCase):
    def test_untagged_legacy_text(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'national_gcn_2011_2013.txt'
            payload = b'State|Entity Name|Entity Code\nNM|Pe\xf1a|0001\n'
            source.write_bytes(payload)
            fields = ['State', 'Entity Name', 'Entity Code']
            request = dict(path=str(source), directory=directory, format='txt',
                           field_names=fields, max_bytes=len(payload)+1, max_records=10)
            def probe(**options):
                return subprocess.run([PYTHON, '-c', PROBE_PROGRAM, json.dumps(request | options)],
                                      capture_output=True, text=True, timeout=15)
            result = probe()
            self.assertEqual(result.returncode, 0, result.stderr)
            sample = json.loads(result.stdout)
            self.assertEqual(sample['sample_input_bytes'], len(payload))
            self.assertEqual(sample['source_field_names'], fields)
            self.assertEqual(sample['sample_rows'], 1)
            self.assertTrue(sample['complete_input'])
            self.assertEqual(sample['latin1_fallback_lines'], 1)
            self.assertIn('unverified', sample['text_decoding_limitation'])
            subprocess.run([PYTHON, '-c', 'import sys; import pyarrow.parquet as pq; '
                            'assert pq.read_table(sys.argv[1]).to_pylist() == '
                            '[dict(field_000000="NM", field_000001="Peña", field_000002="0001")]',
                            str(Path(directory) / 'sample.parquet')], check=True, timeout=15)
            self.assertIsNone(_next_group_pass({}, {'measurements': [dict(sample, **{'pass': 'primary'})]}))
            self.assertFalse(json.loads(probe(max_records=1).stdout)['complete_input'])
            self.assertIn('UnicodeDecodeError', probe(encoding='utf-8').stderr)


if __name__ == '__main__':
    unittest.main()
