import json
from pathlib import Path
import tempfile
import unittest

import substancenet_census_measurements as m
from substancenet_census_worker_measurement import run_group_job


class PersistedExportReceiptJob(unittest.TestCase):
    def test_failed_jobs_resolve_without_resampling_or_claiming_export_sizes(self):
        groups = [(29, ['address-tables/iqies/manifest.json', 'address-tables/iqies/2025-07-01/manifest.json']),
                  (29, ['address-tables/iqies/2023-10-01/manifest.json', 'address-tables/iqies/2024-01-01/manifest.json']),
                  (50, ['native-originals/pq3u-a6vs.csv.gz.profile.json'])]
        for row, paths in groups:
            with self.subTest(row=row, paths=paths), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                receipt = root / 'result.json'
                ledger_path = root / 'ledger.sqlite'
                ledger = m.MeasurementLedger(ledger_path, 'test')
                ledger.configure({"max_bytes": 0, "max_samples": 0})
                ledger.close()
                tables = [{'row': row, 'source_path': path, 'asset_id': path, 'table_id': path,
                           'row_count': 38415, 'schema_id': 'export-schema'} for path in paths]
                job = {'version': m.JOB_VERSION, 'group': {'group_id': 'g', 'row': row, 'plan_fingerprint': 'f',
                       'tables': tables, 'field_names': ['prvdr_num']}, 'receipt_path': str(receipt),
                       'ledger_path': str(ledger_path), 'budget_epoch': 'test', 'work_id': 'measurement:g',
                       'input_signature': 'test-input'}
                job_path = root / 'job.json'
                original = json.dumps(job)
                job_path.write_text(original)
                receipt.write_text(json.dumps({'state': 'failed', 'complete': False, 'attempted': True,
                                               'attempts': 1, 'plan_fingerprint': 'f', 'measurements': [],
                                               'reason': 'Native schema omitted a JSON field'}))

                def no_probe(*args):
                    self.fail('Receipt must not be sampled as its export')

                result = run_group_job(job_path, run_probe=no_probe)
                self.assertEqual(result['state'], 'completed', result)
                self.assertEqual(result['budget']['samples_attempted'], 0)
                self.assertEqual(result['completion_details']['saved_measurements'], 0)
                predictions = list(m._group_predictions(json.loads(receipt.read_text())))
                self.assertEqual([p['source_path'] for p in predictions], paths)
                for prediction in predictions:
                    self.assertEqual(prediction['representation'], 'retained metadata evidence')
                    self.assertIsNone(prediction['low_bytes'])
                    self.assertIsNone(prediction['high_bytes'])
                self.assertEqual(job_path.read_text(), original)
                self.assertTrue(run_group_job(job_path, run_probe=no_probe)['reused_completed'])
        self.assertFalse(m._export_receipt(29, 'address-tables/iqies/2025-07-01/export.json'))


if __name__ == '__main__':
    unittest.main()
