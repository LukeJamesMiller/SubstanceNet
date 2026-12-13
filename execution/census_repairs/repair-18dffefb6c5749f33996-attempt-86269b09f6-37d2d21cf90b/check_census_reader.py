import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import substancenet_census_measurements as m


class ReceiptPlanning(unittest.TestCase):
    def test_export_receipts_are_not_observation_payloads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def source(row, paths):
                assets, tables = [], []
                for i, relative in enumerate(paths):
                    path = root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text('{"records":58001,"fields":["id"]}' if relative.endswith('.json') else 'id\n001\n')
                    assets.append(dict(asset_id=str(i), path=relative, local_path=str(path)))
                    tables.append(dict(table_id=str(i), asset_id=str(i), schema_id='schema',
                                       row_count=58001, row_count_evidence='Recorded', evidence=[relative]))
                return dict(row=row, assets=assets, tables=tables,
                            schemas=[dict(schema_id='schema', fields=['id'])])

            iqies = source(29, ['address-tables/iqies/manifest.json', *[
                f'address-tables/iqies/{date}/manifest.json' for date in
                ('2023-10-01', '2024-01-01', '2025-07-01')]])
            fcc = source(50, ['native-originals/pq3u-a6vs.csv.gz.profile.json'])
            native = source(1, ['table.csv', 'another/manifest.json'])
            expected = m.build_plan([native], {})
            original_locator = m._locator
            def locate(asset, table):
                self.assertIn(asset['path'], {'table.csv', 'another/manifest.json'})
                return original_locator(asset, table)
            with patch.object(m, '_locator', side_effect=locate):
                result = m.build_plan([iqies, fcc, native], {})
            self.assertEqual(result['groups'], expected['groups'])
            self.assertEqual(result['group_count'], 2)
            retained = result['native_retained']
            self.assertEqual(len(retained), 5)
            for entry in retained:
                self.assertEqual(entry['representation'], 'retained metadata evidence')
                self.assertEqual(entry['evidence'], [entry['source_path']])
                self.assertIn('requires a payload measurement', entry['encoding_estimate'])
            self.assertEqual(iqies['schemas'][0]['fields'], ['id'])
            self.assertEqual(fcc['tables'][0]['row_count'], 58001)


if __name__ == '__main__':
    unittest.main()
