import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from substancenet_census_inventory import (
    _archive_profile, _index_recorded_archive_tables, _recorded_archive_members,
)
from substancenet_census_storage import SQLiteStore


class ArchiveLookupTest(unittest.TestCase):
    def test_archive_lookup_does_not_scan_growing_profile_catalog(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / 'roads.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('roads.custom', b'covered by exact retained descriptor')
                archive.writestr('unresolved.custom', b'no native reader')
            store = SQLiteStore(Path(work) / 'catalog.sqlite')
            self.addCleanup(store.close)
            tables, schemas = store.mapping('tables'), store.mapping('schemas')
            fields = [{'name': 'LANES', 'unit': 'lanes'}, {'name': 'SUPPRESS_FLAG'}]
            schemas['roads'] = {'fields': fields}
            descriptor = {'asset_id': 'roads', 'archive_member': 'roads.custom',
                          'schema_complete': True, 'schema_id': 'roads', 'row_count': None}
            tables['recorded'] = descriptor
            tables['incomplete'] = {**descriptor, 'archive_member': 'unresolved.custom',
                                    'schema_complete': False}
            index = _index_recorded_archive_tables(store, tables, None)
            for n in range(50):
                tables[f'profile-{n}'] = {**descriptor, 'asset_id': f'previous-{n}'}
            with patch.object(type(tables), 'values', side_effect=AssertionError('full catalog scan')), \
                 patch.object(type(tables), 'items', side_effect=AssertionError('full catalog scan')):
                members = _recorded_archive_members('roads', index, tables, schemas)
                self.assertEqual(_recorded_archive_members('absent', index, tables, schemas), {})
            profile = _archive_profile(path, {'asset_id': 'roads', 'format': 'zip'},
                                       {'recorded_members': members}, None, None)
            self.assertTrue(profile['complete_member_inventory'])
            self.assertFalse(profile['schema_complete'])
            self.assertEqual(profile['pending_members'][0]['member'], 'unresolved.custom')
            saved = profile['member_profiles'][0]
            self.assertEqual(list(saved['fields']), fields)
            self.assertFalse(saved['sampling']['complete_record_count'])


if __name__ == '__main__':
    unittest.main()
