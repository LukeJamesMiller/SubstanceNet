import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from substancenet_census_inventory import _refine_asset_disposition
from substancenet_census_readers import archive_profile

ROOT = 'private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/'
MEMBER = 'access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/validate.py'


class RecoveryCheck(unittest.TestCase):
    def test_git_controls(self):
        for name in ('index', 'staged.patch', 'working.patch'):
            asset = dict(path=ROOT + name, acquired=True, registered=False, size_bytes=0, evidence=['receipt'])
            value = _refine_asset_disposition(asset)
            self.assertEqual(value['role'], 'working_artifact')
            self.assertFalse(value['acquired'])
            self.assertEqual(value['evidence'], ['receipt'])
            self.assertEqual(value['size_bytes'], 0)
            self.assertTrue(_refine_asset_disposition(dict(asset, registered=True, acquired=True))['acquired'])
        self.assertTrue(_refine_asset_disposition(dict(path=ROOT + 'data.csv', acquired=True, registered=False))['acquired'])

    def test_archive(self):
        asset = dict(path=ROOT + 'files.tar', format='tar', asset_id='tar')
        options = dict(source_row=34, sample_rows=10, sample_bytes=4096)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'fixture.tar'
            for extra in ([], [('other/validate.py', b'unsupported')]):
                with tarfile.open(path, 'w') as archive:
                    for name, data in [(MEMBER, b'raise AssertionError'), ('data.csv', b'series_id,value,flag\nA,0,\nB,,S\n')] + extra:
                        info = tarfile.TarInfo(name)
                        info.size = len(data)
                        archive.addfile(info, io.BytesIO(data))
                result = archive_profile(path, asset, options)
                self.assertTrue(result['complete_member_inventory'])
                self.assertEqual(len(result['members']), 2 + len(extra))
                self.assertEqual(result['members'][0]['profile_status'], 'documentary/format companion described')
                self.assertEqual([f['name'] for f in result['member_profiles'][0]['fields']], ['series_id', 'value', 'flag'])
                self.assertEqual(result['schema_complete'], not extra)
                self.assertEqual([p['member'] for p in result['pending_members']], [name for name, _ in extra])


if __name__ == '__main__':
    unittest.main()
