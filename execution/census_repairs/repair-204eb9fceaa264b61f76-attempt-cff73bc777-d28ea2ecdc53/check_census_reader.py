import ast
import unittest
from pathlib import Path
from unittest.mock import patch
from substancenet_census_worker_acs_editions import bind


class Editions(unittest.TestCase):
    def test_recorded_members_bound_without_payload_or_false_completion(self):
        ast.parse(Path('substancenet_census_worker_metadata.py').read_text())
        template = '2017_5yr_Summary_FileTemplates.zip'
        geo = '2017_ACS_Geography_Files.zip'
        data = 'All_Geographies_Not_Tracts_Block_Groups.tar'
        assets, docs = {}, {}
        container = 'Alabama.zip'
        for name, profile in [(template, dict(members=1, member_names=['geo.xls'])),
                              (geo, dict(member_names=['g20175al.csv', 'g20175al.txt'])),
                              (data, dict(sequence_pairs=1, sequence_containers=[container], member_names=[
                                  container + '!e20175al0001000.txt', container + '!m20175al0001000.txt']))]:
            assets['native-2017/' + name] = {'sha256': name}
            docs['native-originals/2017/' + name + '.sidecar.json'] = (
                dict(file_name=name, sha256=name, year=2017, status='complete', profile=profile), name)
        docs['native-originals/2017/sequence-dictionary.json.gz'] = (
            dict(geography=dict(member='geo.xls', fields=['LOGRECNO', 'GEOID']),
                 sequences={'0001': {'e': {'fields': ['LOGRECNO', 'EST']}, 'm': {'fields': ['LOGRECNO', 'MOE']}}}), 'dictionary')
        results = {}
        def table(asset, fields, doc, ref, *, label, **extra):
            results[label] = fields, extra
        def run():
            with patch('builtins.open', side_effect=AssertionError('unexpected payload read')):
                bind(assets, docs, lambda fields, *_args, **_kwargs: fields, table)
        run()
        self.assertEqual(results['sequence 0001 e'][0], ['LOGRECNO', 'EST'])
        self.assertEqual(results['sequence 0001 m'][0], ['LOGRECNO', 'MOE'])
        self.assertEqual(results['geography CSV partitions'][1]['members'], ['g20175al.csv'])
        self.assertIn('census_documentary_disposition', assets['native-2017/' + template])
        results.clear()
        assets['native-2017/' + geo]['sha256'] = 'different'
        docs['native-originals/2017/' + data + '.sidecar.json'][0]['profile']['sequence_pairs'] = 2
        run()
        self.assertFalse(results)


if __name__ == '__main__':
    unittest.main()
