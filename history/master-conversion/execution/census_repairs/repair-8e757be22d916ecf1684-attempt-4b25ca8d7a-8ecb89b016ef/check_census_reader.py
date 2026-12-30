import io
import tarfile
import tempfile
import unittest
from pathlib import Path

from substancenet_census_readers import archive_profile


class LausArchiveTest(unittest.TestCase):
    def test_recovery_companions_and_pending_payload(self):
        prefix = 'access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/'
        companions = {'attachment-robots.txt': b'User-agent: *\nDisallow: /\n',
                      'download_probe.py': b'raise AssertionError()\n', 'probe.py': b'raise AssertionError()\n'}
        asset = {'asset_id': 'recovery', 'format': 'tar', 'path':
                 'private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar'}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'files.tar'
            for extra in ({}, {'unknown.py': b'pass\n'}):
                with tarfile.open(path, 'w') as archive:
                    for name, data in {**{prefix + k: v for k, v in companions.items()},
                                       'native.csv': b'area,value,flag\nA,0,\nB,,S\n', **extra}.items():
                        member = tarfile.TarInfo(name)
                        member.size = len(data)
                        archive.addfile(member, io.BytesIO(data))
                result = archive_profile(path, asset, {'source_row': 34, 'sample_rows': 10, 'sample_bytes': 4096})
                self.assertEqual(result['schema_complete'], not extra)
                self.assertTrue(result['complete_member_inventory'])
                self.assertEqual(len(result['members']), 4 + len(extra))
                self.assertEqual([x['member'] for x in result['pending_members']], list(extra))
                self.assertEqual([p['archive_member'] for p in result['member_profiles']], ['native.csv'])
                self.assertEqual([f['name'] for f in result['member_profiles'][0]['fields']], ['area', 'value', 'flag'])
                for member in result['members'][:3]:
                    self.assertEqual(member['profile_status'], 'documentary/format companion described')
            unrelated = archive_profile(path, {**asset, 'path': 'other/files.tar'}, {'source_row': 34})
            self.assertFalse(unrelated['schema_complete'])
            self.assertIn(prefix + 'probe.py', [x['member'] for x in unrelated['pending_members']])


if __name__ == '__main__':
    unittest.main()
