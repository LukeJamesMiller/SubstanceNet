import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import substancenet_census_inventory as inventory
import substancenet_census_worker_metadata as worker


class ACSMetadataTest(unittest.TestCase):
    def test_shared_schema_preserves_partition_evidence_and_pending_gap(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            assets = []

            def asset(path, document=None):
                item = dict(asset_id=path, product_id=path, path=path,
                            format='json' if document is not None else 'csv.gz',
                            role='metadata' if document is not None else 'original')
                if document is not None:
                    local = root / path
                    local.parent.mkdir(parents=True, exist_ok=True)
                    local.write_text(json.dumps(document))
                    item['local_path'] = str(local)
                assets.append(item)

            asset('native-originals/2016/dictionary.json', {'sequences': {'0022': {
                'e': {'fields': ['GEOID', 'estimate'], 'labels': {'estimate': 'Estimate'}}}}})
            for index in range(40):
                prefix = f'2012-2016/ky/{index}/0022/'
                asset(prefix + 'reading.json', {'pooled_period': [2012, 2016],
                      'members': {'e': {'row_count': index}}})
                asset(prefix + 'e.csv.gz')
            asset('2012-2016/ky/0/0022/m.csv.gz')
            with patch.object(inventory, '_candidate_keys', wraps=inventory._candidate_keys) as keys:
                result = worker.profile_source(root, 'first-2025-12', {'row': 47, 'assets': assets},
                                               root / 'scratch', {}, None, None)
            self.assertEqual(keys.call_count, 1)
            self.assertEqual(len(result['schemas']), 1)
            self.assertEqual([f['name'] for f in result['schemas'][0]['fields']], ['GEOID', 'estimate'])
            self.assertEqual(len(result['tables']), 40)
            self.assertEqual({t['row_count'] for t in result['tables']}, set(range(40)))
            self.assertTrue(all(t['coverage']['period_end'] == 2016 for t in result['tables']))
            self.assertEqual(result['metrics']['targeted_payload_inspections'], 0)
            completion = result['evidence_completion']
            self.assertFalse(completion['complete'])
            self.assertEqual(completion['assets_pending'], 1)
            self.assertEqual(completion['products_complete'], 40)


if __name__ == '__main__':
    unittest.main()
