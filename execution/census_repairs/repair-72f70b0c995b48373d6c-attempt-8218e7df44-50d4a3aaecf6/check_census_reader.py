import json
from pathlib import Path
import tempfile
import unittest

import substancenet_census_measurements as m
from substancenet_census_worker_measurement import run_group_job


class SidecarRepair(unittest.TestCase):
    def test_retained_failed_jobs(self):
        base = Path(__file__).resolve().parents[4] / 'representation-probes'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for prefix in ('9c176', 'b4a0', 'b996', 'e51c', 'f5c6'):
                with self.subTest(group=prefix):
                    original = sorted((base / 'measurement-jobs').glob(f'layout-measurement-group-{prefix}*.json'))[-1]
                    job = json.loads(original.read_text())
                    group = job['group']
                    receipt = root / (prefix + '.json')
                    old = json.loads((base / 'measurement-results' / (group['group_id'] + '.json')).read_text())
                    receipt.write_text(json.dumps(old))
                    job.update(receipt_path=str(receipt), ledger_path=str(root / (prefix + '.sqlite')), temporary_directory=directory)
                    ledger = m.MeasurementLedger(job['ledger_path'], job['budget_epoch'])
                    ledger.configure(job['configuration'])
                    ledger.close()
                    descriptor = root / (prefix + '.job.json')
                    descriptor.write_text(json.dumps(job))
                    def no_probe(*args):
                        self.fail('metadata sidecar must not consume a payload probe')
                    result = run_group_job(descriptor, run_probe=no_probe)
                    self.assertTrue(result['complete'], result)
                    saved = json.loads(receipt.read_text())
                    self.assertEqual(saved['measurements'], old['measurements'])
                    predictions = list(m._group_predictions(saved))
                    self.assertEqual([p['table_id'] for p in predictions], [t['table_id'] for t in group['tables']])
                    self.assertTrue(all(p['native_fallback'] and p['low_bytes'] is None for p in predictions))
                    self.assertTrue(run_group_job(descriptor, run_probe=no_probe)['reused_completed'])

    def test_new_plan_retains_sidecar_and_csv_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            native = Path(directory) / 'data.csv'
            native.write_text('code\n0\n')
            def entry(key, path, fmt):
                return {'asset_id': key, 'path': str(path), 'local_path': str(path), 'format': fmt, 'size_bytes': 7}
            assets = [entry('csv', native, 'csv'), entry('profile', str(native) + '.profile.json', 'json')]
            tables = [{'asset_id': k, 'table_id': k, 'schema_id': 'schema', 'row_count': 1, 'row_count_evidence': 'Recorded'} for k in ('csv', 'profile')]
            plan = m.build_plan([{'row': 29, 'assets': assets, 'tables': tables, 'schemas': [{'schema_id': 'schema', 'fields': ['code']}]}], {})
            self.assertEqual(plan['native_retained'][0]['schema_id'], 'schema')
            self.assertEqual(plan['native_retained'][0]['table_id'], 'profile')
            self.assertEqual(plan['groups'][0]['field_names'], ['code'])
            self.assertEqual(plan['groups'][0]['tables'][0]['row_count'], 1)


if __name__ == '__main__':
    unittest.main()
