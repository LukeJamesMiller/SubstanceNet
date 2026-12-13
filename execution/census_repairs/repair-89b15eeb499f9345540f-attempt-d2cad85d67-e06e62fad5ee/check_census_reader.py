import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

import substancenet_census_measurements as m
from substancenet_census_worker_measurement import run_group_job


class StaleManifestJobs(unittest.TestCase):
    def test_failed_groups_resolve_without_probing_and_are_reused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = m.MeasurementLedger(root / 'ledger.sqlite', 'test')
            config = dict(max_bytes=0, max_samples=0, max_seconds=0)
            ledger.configure(config)
            ledger.close()
            probe = Mock(side_effect=AssertionError('manifest is not an observation payload'))
            for dataset, count, width in [('c67e-jknh', 72746278, 17), ('jdr4-3q4p', 78062083, 15)]:
                source = f'api-pages/{dataset}.json'
                table = dict(row=50, table_id=dataset, asset_id=dataset, source_path=source, row_count=count)
                group = dict(row=50, group_id=dataset, plan_fingerprint=dataset, tables=[table],
                             field_names=[f'field_{i}' for i in range(width)])
                path, receipt = root / dataset, root / (dataset + '.json')
                job = dict(version=m.JOB_VERSION, group=group, work_id=dataset, input_signature=dataset,
                           receipt_path=str(receipt), ledger_path=str(root / 'ledger.sqlite'), budget_epoch='test')
                path.write_text(json.dumps(job))
                receipt.write_text(json.dumps(dict(state='failed', complete=False, plan_fingerprint=dataset,
                                                   primary_failure='No complete native record fits the measurement allowance')))
                original_job = path.read_bytes()
                result = run_group_job(path, run_probe=probe)
                self.assertEqual(result['state'], 'completed')
                saved = m._read_job_json(receipt)
                prediction, = m._group_predictions(saved)
                self.assertEqual(prediction['table_id'], dataset)
                self.assertEqual(prediction['evidence_label'], 'Unknown')
                self.assertTrue(prediction['native_fallback'])
                self.assertIsNone(prediction['low_bytes'])
                self.assertEqual(result['budget']['samples_attempted'], 0)
                self.assertEqual(path.read_bytes(), original_job)
                self.assertTrue(run_group_job(path, run_probe=probe)['reused_completed'])
            probe.assert_not_called()
            self.assertFalse(m._is_fcc_bundle_manifest(50, 'api-pages/a/page.json'))
            self.assertFalse(m._is_fcc_bundle_manifest(49, 'api-pages/a.json'))


if __name__ == '__main__':
    unittest.main()
