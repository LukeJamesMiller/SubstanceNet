import tempfile
import unittest
import zipfile
from pathlib import Path

from substancenet_census_readers import archive_profile


class AffPepTest(unittest.TestCase):
    def profile(self, bundle, metadata):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / (bundle + '.zip')
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(bundle + '.txt', 'Notes:\n(X) Not applicable.\n')
                archive.writestr('aff_download_readme_ann.txt', 'Metadata: transposed header information.\n')
                archive.writestr(bundle + '_metadata.csv', metadata)
            return archive_profile(path, {'path': path.name, 'asset_id': bundle, 'format': 'zip'}, {'source_row': 2})

    def test_ranking_metadata_and_notes(self):
        for product in ('PEPANNCHG', 'PEPCUMCHG'):
            bundle = f'PEP_2016_{product}.ST05'
            result = self.profile(bundle, 'GEO.id,Id\nGC.display-label,Geography,GC.display-label\nnumdiff,"Change, Number"\n')
            self.assertTrue(result['schema_complete'], result['pending_members'])
            self.assertEqual(len(result['members']), 3)
            profile, = result['member_profiles']
            self.assertEqual([f['name'] for f in profile['fields']], ['GEO.id', 'GC.display-label', 'GC.display-label', 'numdiff'])
            self.assertEqual(profile['fields'][-1]['description'], 'Change, Number')
            self.assertEqual(profile['fields'][1]['evidence'], [bundle + '.zip#' + bundle + '_metadata.csv'])
            self.assertIsNone(profile['row_count'])

    def test_agesex_notes(self):
        result = self.profile('PEP_2016_PEPAGESEX', 'GEO.id,Id\nGEO.id2,Id2\n')
        self.assertTrue(result['schema_complete'], result['pending_members'])
        self.assertEqual(len(result['member_profiles']), 1)

    def test_unexpected_metadata_stays_pending(self):
        result = self.profile('PEP_2016_PEPANNCHG.ST05', 'GEO.id,Id\nbad,layout,extra\n')
        self.assertFalse(result['schema_complete'])
        pending, = result['pending_members']
        self.assertEqual(pending['kind'], 'execution')
        self.assertIn('Unexpected AFF', pending['reason'])


if __name__ == '__main__':
    unittest.main()
