import tempfile
import unittest
import zipfile
from pathlib import Path

from substancenet_census_readers import archive_profile


class PopulationArchiveTest(unittest.TestCase):
    def profile(self, table, metadata, extra=None):
        stem = 'PEP_2017_' + table
        members = {
            stem + '.txt': 'Notes: (X) Not applicable.\n',
            'aff_download_readme_ann.txt': 'This archive contains data and documentation.\n',
            stem + '_metadata.csv': metadata,
            stem + '_with_ann.csv': 'GEO.id,respop72017\ncounty,0\n',
        }
        members.update(extra or {})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / (stem + '.zip')
            with zipfile.ZipFile(path, 'w') as archive:
                for name, content in members.items():
                    archive.writestr(name, content)
            return archive_profile(path, {'path': path.name, 'format': 'zip', 'asset_id': stem},
                                   {'source_row': 2})

    def test_notes_and_native_fields(self):
        result = self.profile('PEPAGESEX', 'GEO.id,Id\nrespop72017,Population\n')
        self.assertTrue(result['schema_complete'], result['pending_members'])
        self.assertEqual(len(result['members']), 4)
        self.assertEqual(sum('documentary' in m['profile_status'] for m in result['members']), 2)
        data = next(p for p in result['member_profiles'] if p['archive_member'].endswith('_with_ann.csv'))
        self.assertEqual(len(data['fields']), 2)

    def test_transposed_metadata_preserves_tokens(self):
        result = self.profile('PEPANNCHG.ST05', 'GEO.id,Id\nGC.display-label,Geography,GC.display-label\n')
        self.assertTrue(result['schema_complete'], result['pending_members'])
        metadata = next(p for p in result['member_profiles'] if p['archive_member'].endswith('_metadata.csv'))
        self.assertEqual(metadata['native_structure']['transposed_header_records'][-1],
                         ['GC.display-label', 'Geography', 'GC.display-label'])
        self.assertEqual(len(metadata['fields']), 3)

    def test_unexpected_structure_stays_pending(self):
        result = self.profile('PEPANNCHG.ST05', 'id,label,unexpected\n',
                              {'other.txt': 'Unknown fixed-width payload\n'})
        self.assertFalse(result['schema_complete'])
        self.assertEqual({p['member'] for p in result['pending_members']},
                         {'PEP_2017_PEPANNCHG.ST05_metadata.csv', 'other.txt'})


if __name__ == '__main__':
    unittest.main()
