import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from substancenet_census_inventory import _Checkpoint, _cached_document, _document_nodes


class ReceiptCheck(unittest.TestCase):
    def test_warm_acs_receipt_keeps_fields_without_catalog_repacking(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'receipt.json'
            source.write_text(json.dumps({'tables': {'e.csv.gz': {'fields': ['GEOID', 'B01001_001E'], 'row_count': 1, 'schema_complete': False}}}))
            cache = _Checkpoint(root)
            try:
                cold, size = _cached_document(source, cache)
                self.assertGreater(size, 0)
                expected = [(label, [f['name'] for f in fields], node['schema_complete']) for label, node, fields in _document_nodes(cold, ['receipt.json'])]
                with patch.object(cache.store, '_new', side_effect=AssertionError('warm cache repacked receipt')):
                    warm, size = _cached_document(source, cache)
                    self.assertEqual(size, 0)
                actual = [(label, [f['name'] for f in fields], node['schema_complete']) for label, node, fields in _document_nodes(warm, ['receipt.json'])]
                self.assertEqual(actual, expected)
                self.assertEqual(actual, [('e.csv.gz', ['GEOID', 'B01001_001E'], False)])
            finally:
                cache.close()


if __name__ == '__main__':
    unittest.main()
