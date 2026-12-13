import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import substancenet_census_worker_acs_archives as acs
from substancenet_census_worker_metadata import profile_source
from substancenet_census_readers import open_binary


class ACSArchives(unittest.TestCase):
    def test_remote_originals_from_retained_metadata(self):
        root = Path('/home/substancenet/SubstanceNet/snapshots/first-2025-12/row_47')
        member = '2020-2024/B01001/receipt.json'
        with TemporaryDirectory() as temp:
            work = Path(temp)
            assets = []
            for path in sorted(acs.DESCRIPTORS | {acs.DICTIONARY, member}):
                with (gzip.open if path.endswith('.gz') else open)(root / path, 'rt') as stream:
                    doc = json.load(stream)
                if path == acs.CATALOG:
                    doc = {'B01001': doc['B01001']}
                elif path == acs.DATA + '.reassembly.json':
                    doc['profile']['members'] = [name for name in doc['profile']['members'] if name.endswith('/') or name.endswith('-b01001.dat')]
                elif path == acs.DICTIONARY:
                    doc = {'templates/2016_SFGeoFileTemplate.xls': doc['templates/2016_SFGeoFileTemplate.xls']}
                local = work / Path(path).name
                with (gzip.open if path.endswith('.gz') else open)(local, 'wt') as stream:
                    json.dump(doc, stream)
                assets.append(dict(path=path, asset_id=path, product_id=path, local_path=str(local), role='metadata', format='json.gz' if path.endswith('.gz') else 'json'))
                if path.endswith(('.sidecar.json', '.reassembly.json')):
                    name = path.split('.zip')[0] + '.zip'
                    assets.append(dict(path=name, asset_id=name, product_id=name, sha256=doc['sha256'], role='original', format='zip'))
            record = dict(row=47, assets=assets)
            with patch('substancenet_census_readers.open_binary', wraps=open_binary) as reads:
                result = profile_source(work, 'first-2025-12', record, work / 'cache', {}, None, None)
                self.assertEqual(reads.call_count, 6)
            self.assertTrue(result['evidence_completion']['complete'], result['evidence_completion']['pending'])
            self.assertEqual(result['metrics']['targeted_payload_inspections'], 0)
            self.assertEqual({t['row_count'] for t in result['tables']}, {579046, 616690})
            self.assertEqual(len(result['fields']), 152)
            assets[:] = [a for a in assets if a['path'] != member]
            result = profile_source(work, 'first-2025-12', record, work / 'cache', {}, None, None)
            self.assertFalse(result['evidence_completion']['complete'])
            self.assertEqual(result['evidence_completion']['assets_pending'], 1)


if __name__ == '__main__':
    unittest.main()
