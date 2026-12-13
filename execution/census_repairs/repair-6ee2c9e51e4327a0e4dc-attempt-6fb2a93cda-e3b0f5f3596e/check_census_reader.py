import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from substancenet_census_inventory import profile_source


class HandoffCheck(unittest.TestCase):
    def exercise(self, row, name, fmt, payload, fields):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / 'repository'
            directory = repo / 'snapshots' / 'fixture' / f'row_{row}'
            directory.mkdir(parents=True)
            private = root / '.substancenet-drive' / 'fixture-id'
            private.parent.mkdir(parents=True)
            if row == 35:
                volume = root / 'drive-originals' / private.name
                volume.mkdir(parents=True)
                private.symlink_to(volume, target_is_directory=True)
            else:
                private.mkdir()
            target = (private / name).resolve()
            target.write_bytes(payload)
            entry = dict(drive_file_id='fixture-id', file_bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())
            (directory / 'manifest.json').write_text(json.dumps({'external_originals': {name: entry}}))
            receipt = repo / 'collection_records/drive/transfers/fixture-id.json'
            receipt.parent.mkdir(parents=True)
            receipt.write_text(json.dumps(dict(entry, result='staged', file_name=name)))
            asset = dict(asset_id='a', path=name, format=fmt, size_bytes=len(payload), sha256=entry['sha256'],
                         role='original', product_id='p', registered=True, acquired=True,
                         evidence=[str((directory / 'manifest.json').relative_to(repo))], evidence_reference=name)
            record = dict(row=row, assets=[asset], products=[dict(product_id='p')])
            emit = lambda *args, **kwargs: None
            def profile():
                return profile_source(repo, 'fixture', record, root, {'sample_rows': 10, 'sample_bytes': 4096}, emit, None)
            with patch('pathlib.Path.home', return_value=root):
                result = profile()
                self.assertTrue(result['evidence_completion']['complete'], [dict(x) for x in result['issues']])
                self.assertEqual(result['evidence_completion']['version'], 'native-evidence-2')
                self.assertEqual(result['assets'][0]['local_path'], str(target))
                self.assertIn(str(receipt.relative_to(repo)), result['assets'][0]['evidence'])
                self.assertEqual({f['name'] for f in result['fields']}, set(fields))
                target.unlink()
                result = profile()
                self.assertFalse(result['evidence_completion']['complete'])
                self.assertEqual(result['evidence_completion']['assets_pending'], 1)

    def test_laus(self):
        self.exercise(34, 'la.period', 'period', b'period\tperiod_abbr\tperiod_name\nM01\tJAN\tJanuary\n',
                      ['period', 'period_abbr', 'period_name'])

    def test_qcew(self):
        payload = io.BytesIO()
        with zipfile.ZipFile(payload, 'w') as archive:
            archive.writestr('2017.q1 01001 Autauga County.csv', 'area_fips,disclosure_code,month1_emplvl\n01001,,0\n01001,N,\n')
        self.exercise(35, '2017_qtrly_by_area.zip', 'zip', payload.getvalue(),
                      ['area_fips', 'disclosure_code', 'month1_emplvl'])


if __name__ == '__main__':
    unittest.main()
