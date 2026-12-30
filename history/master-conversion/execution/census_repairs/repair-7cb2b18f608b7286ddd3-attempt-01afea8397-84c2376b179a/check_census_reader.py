import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from substancenet_census_inventory import profile_source
from substancenet_census_worker_lodes_od import SPEC


class LodesOD(unittest.TestCase):
    def test_remote_native_layout_and_unmatched_evidence(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            assets = []
            for year, version in ((2021, '8.5'), (2022, '8.4'), (2023, '8.5')):
                name = f'al_od_aux_JT00_{year}.csv.gz'
                local = root / (name + '.sidecar.json')
                local.write_text(json.dumps(dict(
                    file_name=name, sha256='a' * 64, release=f'Release Format Version {version}',
                    source_address=f'https://lehd.ces.census.gov/data/lodes/LODES8/al/od/{name}',
                    block_pair_records=0, coverage_start=f'{year}-01-01')))
                assets.extend([
                    dict(path=name, asset_id=str(year), format='csv.gz', role='data',
                         product_id='od', sha256=('b' if year == 2023 else 'a') * 64),
                    dict(path=local.name, asset_id=f'm{year}', format='json', role='metadata',
                         product_id='od', local_path=str(local), evidence_reference=local.name),
                ])
            result = profile_source(root, 'fixture', dict(row=56, assets=assets), root, {}, None, None)
            completion = result['evidence_completion']
            self.assertEqual(completion['version'], 'native-evidence-2')
            self.assertFalse(completion['complete'])
            self.assertEqual({p['asset_id'] for p in completion['pending']}, {'2022', '2023'})
            self.assertEqual(len(result['tables']), 1)
            table = result['tables'][0]
            self.assertEqual(table['asset_id'], '2021')
            self.assertTrue(table['schema_complete'])
            self.assertEqual(table['row_count'], 0)
            self.assertEqual(table['coverage']['coverage_start'], '2021-01-01')
            self.assertIn(SPEC, table['evidence'])
            fields = result['schemas'][0]['fields']
            self.assertEqual([f['name'] for f in fields],
                             'w_geocode h_geocode S000 SA01 SA02 SA03 SE01 SE02 SE03 SI01 SI02 SI03 createdate'.split())
            self.assertEqual(fields[2]['unit'], 'jobs')


if __name__ == '__main__':
    unittest.main()
