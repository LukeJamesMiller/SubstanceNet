import tempfile
import unittest
import zipfile
from pathlib import Path

from substancenet_census_readers import archive_profile


class AffArchiveTest(unittest.TestCase):
    def profile(self, product, metadata=None, extra=None):
        stem = 'PEP_2018_' + product
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / (stem + '.zip')
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr(stem + '.txt', 'Notes:\nPopulation estimates\n')
                archive.writestr('aff_download_readme_ann.txt', 'Packaging documentation\n')
                if metadata is not None:
                    archive.writestr(stem + '_metadata.csv', metadata)
                if extra:
                    archive.writestr(extra, 'No delimited header\n')
            return archive_profile(path, {'path': path.name, 'asset_id': stem, 'format': 'zip'},
                                   {'source_row': 2})

    def test_age_sex_notes(self):
        result = self.profile('PEPAGESEX')
        self.assertTrue(result['schema_complete'])
        self.assertEqual(len(result['members']), 2)
        self.assertTrue(all(m['profile_status'] == 'documentary/format companion described'
                            for m in result['members']))

    def test_transposed_change_header(self):
        result = self.profile('PEPANNCHG.ST05', 'GEO.id,Id\nGC.display-label,Geography,GC.display-label\nnumdiff,"Change, Number"\n')
        self.assertTrue(result['schema_complete'])
        [profile] = result['member_profiles']
        self.assertEqual([f['name'] for f in profile['fields']],
                         ['GEO.id', 'GC.display-label', 'GC.display-label', 'numdiff'])
        self.assertEqual(profile['fields'][-1]['description'], 'Change, Number')
        self.assertIsNone(profile['row_count'])

    def test_unexpected_layouts_remain_pending(self):
        result = self.profile('PEPANNCHG.ST05', 'unexpected,three,tokens\n', 'unknown.txt')
        self.assertFalse(result['schema_complete'])
        self.assertEqual(len(result['pending_members']), 2)


if __name__ == '__main__':
    unittest.main()
