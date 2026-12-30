import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import substancenet_census_worker_measurement as worker


class FixedWidthRetry(unittest.TestCase):
    def test_saved_failures_resolve_without_payload_or_false_estimates(self):
        m = worker.measurements
        for row, subtypes in [(37, ['']), (46, ['monthly_header_extended', 'monthly_header']), (46, ['agency_header'])]:
            with self.subTest(row=row, subtypes=subtypes), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                tables = [dict(row=row, asset_id='asset', table_id=str(i), source_path='retained', schema_id=s,
                               locator=dict(format='txt', path=str(root / 'est25all.txt'),
                                            container='zip' if row == 46 else None, json_container='member#'+s))
                          for i, s in enumerate(subtypes)]
                group = dict(row=row, group_id='group', plan_fingerprint='plan', tables=tables,
                             field_names=['native_field'], schema_fields={s: ['native_field'] for s in subtypes})
                receipt, path = root / 'receipt.json', root / 'job.json'
                job = dict(version=m.JOB_VERSION, group=group, receipt_path=str(receipt), ledger_path='unused',
                           budget_epoch='epoch', work_id='work', input_signature='signature')
                original = json.dumps(job)
                path.write_text(original)
                receipt.write_text(json.dumps(dict(state='failed', complete=False, plan_fingerprint='plan',
                                                   binding_revision='old', attempts=1, measurements=[])))
                ledger = Mock()
                ledger.snapshot.return_value = {'configuration_revision': 'config'}
                probe = Mock(side_effect=AssertionError('unexpected payload read'))
                with patch.object(m, 'MeasurementLedger', return_value=ledger) as open_ledger:
                    result = worker.run_group_job(path, run_probe=probe)
                    self.assertTrue(result['complete'], result)
                    self.assertTrue(worker.run_group_job(path, run_probe=probe)['reused_completed'])
                    open_ledger.assert_called_once()
                probe.assert_not_called()
                ledger.claim_disk.assert_not_called()
                predictions = list(m._group_predictions(m._read_group_status(receipt)))
                self.assertEqual([p['table_id'] for p in predictions], [t['table_id'] for t in tables])
                for p in predictions:
                    self.assertTrue(p['native_fallback'])
                    self.assertEqual(p['evidence_label'], 'Unknown')
                    self.assertIsNone(p['low_bytes'])
                    self.assertIsNone(p['high_bytes'])
                self.assertEqual(path.read_text(), original)


if __name__ == '__main__':
    unittest.main()
