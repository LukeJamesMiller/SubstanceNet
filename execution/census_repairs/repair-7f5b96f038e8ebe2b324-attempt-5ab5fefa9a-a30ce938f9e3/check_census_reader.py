import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from substancenet_census_storage import DiskSequence, read_source_receipt, write_source_receipt
from substancenet_census_worker_metadata import profile_source


class ACSReceiptTest(unittest.TestCase):
    def test_lazy_inventory_and_reused_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'inventory.json'
            prior = root / 'prior.json'
            asset = dict(asset_id='a', product_id='p', path='2020/data.json.gz',
                         format='json', role='original', size_bytes=123,
                         candidate_locations=['candidate-' + str(i) for i in range(20000)])
            record = dict(row=47, assets=[asset], products=[dict(product_id='p')])
            write_source_receipt(source, {}, record).close()
            write_source_receipt(prior, {}, dict(assets=[asset], tables=[dict(
                table_id='t', asset_id='a', schema_id='s', schema_complete=True, row_count=7)],
                schemas=[dict(schema_id='s', fields=[dict(name='GEO_ID', description='Geographic identifier')])])).close()
            incoming = read_source_receipt(source)['record']
            original_iter = DiskSequence.__iter__

            def guarded_iter(sequence):
                if len(sequence) == 20000:
                    self.fail('Inventory candidate list was expanded during profiling')
                return original_iter(sequence)

            with patch.object(DiskSequence, '__iter__', guarded_iter):
                result = profile_source(root, 'first-2025-12', incoming, root / 'work',
                                        {'retained_profile_path': prior}, None, None)
            self.assertTrue(result['evidence_completion']['complete'])
            self.assertEqual(result['evidence_completion']['version'], 'census-metadata-1')
            self.assertEqual(result['tables'][0]['row_count'], 7)
            self.assertEqual(result['fields'][0]['name'], 'GEO_ID')
            self.assertEqual(result['metrics']['targeted_payload_inspections'], 0)
            self.assertEqual(result['metrics']['artifact_profiles_reused'], 1)
            saved = write_source_receipt(root / 'profile.json', {}, result)
            self.assertEqual(saved['assets'][0]['candidate_locations'][-1], 'candidate-19999')
            self.assertNotIn('native_evidence_complete', incoming['products'][0])
            saved.close()
            incoming.close()


if __name__ == '__main__':
    unittest.main()
