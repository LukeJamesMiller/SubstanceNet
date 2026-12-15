import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from substancenet_census_worker_metadata import profile_source
import substancenet_census_inventory as inventory


class ACS(unittest.TestCase):
    def test_verified_workbook_shared_and_bad_binding_pending(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            assets = []

            def add(path, fmt, doc=None, digest=None):
                local = root / path
                if doc is not None:
                    local.parent.mkdir(parents=True, exist_ok=True)
                    payload = json.dumps(doc).encode()
                    local.write_bytes(gzip.compress(payload) if path.endswith('.gz') else payload)
                assets.append(dict(path=path, format=fmt, asset_id=path, product_id=path,
                                   role='metadata' if doc is not None else 'derived',
                                   local_path=str(local) if doc is not None else None, sha256=digest,
                                   size_bytes=local.stat().st_size if doc is not None else 50))

            template = 'templates/Seq103.xls'
            add('2012-2016/template-dictionary.json.gz', 'json.gz', {template: {
                'sha256': 'a'*64, 'sheets': [{'name': 'M', 'active_columns': 7,
                'rows': [['FILEID', 'FILETYPE', 'STUSAB', 'CHARITER', 'SEQUENCE', 'LOGRECNO', 'B25001_001'],
                         [None]*6 + ['Housing units']]}]}})
            for state, digest in [('ks', 'b'), ('ca', 'b'), ('ny', 'c')]:
                prefix = f'2012-2016/{state}/0103/'
                add(prefix + 'm.csv.gz', 'csv.gz', digest=digest*64)
                add(prefix + 'receipt.json', 'json', {'template_member': template, 'members': {'m': {
                    'sha256': 'b'*64, 'template_sha256': 'a'*64, 'worksheet': 'M',
                    'columns': 8, 'trailing_unlabeled_blank_columns': 1, 'county_rows': 3, 'native_records': 70}}})
            with patch.object(inventory, '_schema', wraps=inventory._schema) as schema_builder:
                result = profile_source(root, 'test', {'row': 47, 'assets': assets}, root, {}, None, None)
            self.assertEqual(schema_builder.call_count, 1)
            self.assertEqual(len(result['tables']), 2)
            self.assertEqual({t['row_count'] for t in result['tables']}, {3})
            fields = result['schemas'][0]['fields']
            self.assertEqual(len(fields), 8)
            self.assertEqual(fields[-2]['description'], 'Housing units')
            self.assertEqual(fields[-1]['name'], '__source_column_008')
            self.assertEqual(result['metrics']['targeted_payload_inspections'], 0)
            self.assertFalse(result['evidence_completion']['complete'])
            self.assertEqual(result['evidence_completion']['assets_pending'], 1)


if __name__ == '__main__':
    unittest.main()
