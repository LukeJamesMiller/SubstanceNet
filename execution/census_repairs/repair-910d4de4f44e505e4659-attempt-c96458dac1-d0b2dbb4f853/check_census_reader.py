import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import substancenet_census_measurements as measurements


class ManifestPlanningCheck(unittest.TestCase):
    def test_fcc_manifests_are_not_native_sampling_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            assets, tables = [], []
            fields = ['blockcode', 'maxaddown']
            for name in ('c67e-jknh', 'jdr4-3q4p', 'native'):
                relative = f'api-pages/{name}.json' if name != 'native' else 'native.json'
                local = Path(directory, relative)
                local.parent.mkdir(exist_ok=True)
                local.write_text('{"bundles": []}' if name != 'native' else '[{"blockcode":"001","maxaddown":0}]')
                assets.append(dict(asset_id=name, format='json', path=relative, local_path=str(local), acquired=True))
                tables.append(dict(table_id=name, asset_id=name, schema_id='schema', row_count=100, row_count_evidence='Recorded', label=relative, evidence=[relative]))
            source = dict(row=50, assets=assets, tables=tables, schemas=[dict(schema_id='schema', fields=fields)])
            original = copy.deepcopy(source)
            with patch.object(measurements, '_locator', wraps=measurements._locator) as locate:
                first = measurements.build_plan([source], {})
                second = measurements.build_plan([source], {})
                self.assertEqual([call.args[0]['asset_id'] for call in locate.call_args_list], ['native', 'native'])
            self.assertEqual(first, second)
            self.assertEqual(source, original)
            self.assertEqual(first['group_count'], 1)
            self.assertEqual(first['groups'][0]['field_names'], fields)
            self.assertEqual(first['groups'][0]['primary_table_id'], 'native')
            self.assertEqual(first['native_retained_table_count'], 2)
            for retained in first['native_retained']:
                self.assertEqual(retained['encoding_estimate'], 'Unknown')
                self.assertEqual(retained['evidence'], [retained['source_path']])
                self.assertFalse(retained['pending_native_evidence'])
            source['schemas'][0]['fields'] = []
            self.assertTrue(measurements.build_plan([source], {})['native_retained'][0]['pending_native_evidence'])


if __name__ == '__main__':
    unittest.main()
