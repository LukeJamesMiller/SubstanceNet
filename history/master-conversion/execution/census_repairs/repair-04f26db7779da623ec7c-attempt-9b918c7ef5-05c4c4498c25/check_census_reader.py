import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import substancenet_census_measurements as m
from substancenet_census_analysis import _evidence_coverage


class SharedSchemaTest(unittest.TestCase):
    def test_shared_encoding_preserves_receipt_identity(self):
        names = ['Féld', 'quoted"name', 'suppression_marker']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'native.csv'
            path.touch()
            asset = dict(asset_id='a', local_path=str(path), format='csv')
            tables = [dict(table_id=str(i), asset_id='a', schema_id='s',
                           row_count=i, row_count_evidence='Recorded') for i in range(40)]
            source = dict(row=55, assets=[asset], tables=tables,
                          schemas=[dict(schema_id='s', fields=names)],
                          evidence_completion=dict(version='census-metadata-1', complete=True,
                                                   metadata_pending=['coverage']))
            original = m._json_chunks
            encodings = []

            def track(value, **kwargs):
                if value == names:
                    encodings.append(1)
                return original(value, **kwargs)

            with patch.object(m, '_json_chunks', track):
                plan = m.build_plan([source], {})
            self.assertEqual(len(encodings), 1)
            self.assertEqual(plan['table_count'], 40)
            group, = plan['groups']
            self.assertEqual(group['schema_fields'], {'s': names})
            stat = path.stat()
            for member in group['tables']:
                self.assertEqual(member['input_fingerprint'], m._identity('measurement-input',
                    [m.VERSION, 'a', member['table_id'], member['locator'], stat.st_size,
                     stat.st_mtime_ns, names, member['row_count'], None]))
            coverage, _ = _evidence_coverage([source])
            self.assertFalse(coverage['complete'])


if __name__ == '__main__':
    unittest.main()
