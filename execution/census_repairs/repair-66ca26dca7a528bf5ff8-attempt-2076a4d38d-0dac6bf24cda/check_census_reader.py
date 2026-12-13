import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from substancenet_census_inventory import _refine_asset_disposition
from substancenet_census_readers import archive_profile


class RecoveryTest(unittest.TestCase):
    def test_verified_disposition_and_native_reader_boundary(self):
        prefix = 'private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_35_c3589372b803/'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'files.tar'
            with tarfile.open(path, 'w') as archive:
                for name, content in [('access_test/drive-usercontent-robots.txt', b'User-agent: *\n'),
                                      ('access_test/probe.py', b'# access test\n'),
                                      ('qcew.csv', b'area_fips,disclosure_code,annual_avg_emplvl\n01001,N,0\n')]:
                    entry = tarfile.TarInfo(name)
                    entry.size = len(content)
                    archive.addfile(entry, io.BytesIO(content))
            asset = dict(path=prefix + 'files.tar', registered=False, acquired=True,
                         role='unclassified', format='tar', asset_id='test')
            # The synthetic mixed archive is a reader control, not evidence
            # about the real verified backup's contents.
            registered = _refine_asset_disposition(dict(asset, registered=True))
            self.assertTrue(registered['acquired'])
            result = archive_profile(path, registered, {'sample_rows': 1})
            profiles = result['member_profiles']
            self.assertFalse(result['schema_complete'])
            self.assertEqual([f['name'] for f in profiles[0]['fields']],
                             ['area_fips', 'disclosure_code', 'annual_avg_emplvl'])
            for name in ('files.tar', 'index'):
                refined = _refine_asset_disposition(dict(asset, path=prefix + name))
                self.assertEqual(refined['role'], 'working_artifact')
                self.assertEqual(refined['path'], prefix + name)
                self.assertFalse(refined['acquired'])
            self.assertTrue(_refine_asset_disposition(dict(asset, path=prefix + 'other.tar'))['acquired'])


if __name__ == '__main__':
    unittest.main()
