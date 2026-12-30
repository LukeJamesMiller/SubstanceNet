import io
import unittest
import zipfile

from substancenet_census_readers import archive_profile


class PepArchive(unittest.TestCase):
    def profile(self, stem, metadata=None, extra=None, budget=None):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('aff_download_readme_ann.txt', '\nAFF packaging instructions\n')
            z.writestr(stem + '.txt', 'Publisher notes\n(X) Not applicable.\n')
            z.writestr(stem + '_with_ann.csv', 'GEO.id,GC.display-label,GC.display-label\n1,0,(X)\n')
            if metadata is not None:
                z.writestr(stem + '_metadata.csv', metadata)
            if extra:
                z.writestr('unknown.txt', 'Unidentified native structure\n')
        return archive_profile(archive, {'path': stem + '.zip', 'asset_id': stem,
                                         'format': 'zip'}, {'source_row': 2}, budget)

    def test_bundles(self):
        age = self.profile('PEP_2015_PEPAGESEX')
        self.assertTrue(age['schema_complete'])
        self.assertEqual(len(age['members']), 3)
        change = self.profile('PEP_2015_PEPANNCHG.ST05',
                              'GEO.id,Id\nGC.display-label,Geography,GC.display-label\n')
        self.assertTrue(change['schema_complete'])
        self.assertEqual(len(change['members']), 4)
        data, metadata = change['member_profiles']
        for profile in (data, metadata):
            self.assertEqual([f['name'] for f in profile['fields']],
                             ['GEO.id', 'GC.display-label', 'GC.display-label'])
        self.assertEqual(metadata['fields'][2]['description'], 'Geography')
        self.assertIsNone(metadata['row_count'])

    def test_unfinished(self):
        stem = 'PEP_2015_PEPANNCHG.ST05'
        result = self.profile(stem, 'unexpected,record,shape\n', extra=True)
        self.assertFalse(result['schema_complete'])
        self.assertEqual({p['member'] for p in result['pending_members']},
                         {stem + '_metadata.csv', 'unknown.txt'})

        class Denied:
            def available(self):
                return 0

        result = self.profile(stem, 'GEO.id,Id\n', budget=Denied())
        self.assertFalse(result['schema_complete'])
        self.assertEqual(len(result['pending_members']), 2)
        self.assertTrue(all(p['kind'] == 'resource' for p in result['pending_members']))


if __name__ == '__main__':
    unittest.main()
