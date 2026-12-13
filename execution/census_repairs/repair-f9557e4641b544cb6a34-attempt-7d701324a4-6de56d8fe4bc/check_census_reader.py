import copy
import unittest
from unittest.mock import patch

import substancenet_census_measurements as m


class SidecarPlanning(unittest.TestCase):
    def test_five_sidecars_preserved_without_scheduling_payload_reads(self):
        cases = [(29, f'address-tables/{p}/manifest.json', None, count)
                 for p, count in [('qies/2021-04-01', 153592), ('clia', 671570),
                                  ('iqies/2025-04-01', 40259)]]
        cases += [(59, name, 'input-hashes.json', 1) for name in ('a.zip', 'b.zip')]
        sources = []
        for i, (row, path, member, count) in enumerate(cases):
            sources.append(dict(row=row, assets=[dict(asset_id=str(i), path=path,
                format='zip' if member else 'json')], schemas=[dict(schema_id='schema',
                fields=['native_field'])], tables=[dict(asset_id=str(i), table_id=str(i),
                schema_id='schema', label=member or path, row_count=count,
                row_count_evidence='Measured', evidence=[path])]))
        before = copy.deepcopy(sources)
        with patch.object(m, '_locator', side_effect=AssertionError('sidecar probe planned')):
            plan = m.build_plan(sources, {})
            self.assertEqual(plan, m.build_plan(sources, {}))
        self.assertEqual(sources, before)
        self.assertEqual(plan['groups'], [])
        self.assertEqual(plan['configuration']['max_samples'], 0)
        self.assertEqual([(r['table_id'], r['schema_id'], r['evidence']) for r in plan['native_retained']],
                         [(str(i), 'schema', [case[1]]) for i, case in enumerate(cases)])
        # A real table under the same CMS path still proceeds to measurement.
        real = copy.deepcopy(sources[0])
        real['assets'][0].update(path='address-tables/clia/part.csv', format='csv', size_bytes=42)
        with patch.object(m, '_local_path', return_value=m.Path(__file__)):
            self.assertEqual(m.build_plan([real], {})['groups'][0]['field_names'], ['native_field'])


if __name__ == '__main__':
    unittest.main()
