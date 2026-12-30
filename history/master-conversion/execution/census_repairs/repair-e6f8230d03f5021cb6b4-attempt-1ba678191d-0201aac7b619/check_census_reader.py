import tempfile
import unittest
import zipfile
from pathlib import Path

from substancenet_census_readers import archive_profile


class AffArchiveTest(unittest.TestCase):
    def profile(self, bundle, metadata):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / (bundle + '.zip')
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(bundle + '.txt', 'Notes:\n(X) Not applicable.\n')
                archive.writestr('aff_download_readme_ann.txt', 'Packaging documentation.\n')
                archive.writestr(bundle + '_metadata.csv', metadata)
            return archive_profile(path, {'path': path.name, 'format': 'zip', 'asset_id': bundle},
                                   {'source_row': 2})

    def test_annres_documents_remain_in_inventory(self):
        result = self.profile('PEP_2015_PEPANNRES', 'GEO.id,Id\nGEO.id2,Id2\n')
        self.assertTrue(result['schema_complete'])
        self.assertEqual(len(result['members']), 3)
        self.assertEqual(len(result['member_profiles']), 1)
        for member in result['members'][:2]:
            self.assertIn('documentary', member['profile_status'])

    def test_cumulative_metadata_preserves_duplicate_field(self):
        result = self.profile('PEP_2015_PEPCUMCHG.ST05',
                              'GEO.id,Id\nGC.display-label,Geography,GC.display-label\n'
                              'numdiff20102015,"Change, 2010 to 2015 - Number"\n')
        self.assertTrue(result['schema_complete'])
        profile, = result['member_profiles']
        self.assertEqual([field['name'] for field in profile['fields']],
                         ['GEO.id', 'GC.display-label', 'GC.display-label', 'numdiff20102015'])
        self.assertEqual(profile['fields'][-1]['description'], 'Change, 2010 to 2015 - Number')
        self.assertIn('#' + profile['archive_member'], profile['fields'][0]['evidence'][0])
        self.assertIsNone(profile['row_count'])

    def test_unrecognized_metadata_layout_stays_pending(self):
        result = self.profile('PEP_2015_PEPCUMCHG.ST05', 'GEO.id,Id,unexpected\n')
        self.assertTrue(result['complete_member_inventory'])
        self.assertFalse(result['schema_complete'])
        pending, = result['pending_members']
        self.assertEqual(pending['kind'], 'execution')
        self.assertTrue(pending['member'].endswith('_metadata.csv'))


if __name__ == '__main__':
    unittest.main()
