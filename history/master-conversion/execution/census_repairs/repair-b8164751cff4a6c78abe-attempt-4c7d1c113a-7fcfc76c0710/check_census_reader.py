import json
from pathlib import Path
import tempfile
import unittest

import substancenet_census_measurements as m
from substancenet_census_worker_measurement import run_group_job


class LegacyEvictionGroup(unittest.TestCase):
    def test_native_fallback_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = 'allstates_monthly_county_2020_2021.csv'
            payload = root / name
            original = b'GEOID,month_filings,filings_avg\n09001,0,\n'
            payload.write_bytes(original)
            tables = [dict(row=45, asset_id='csv', table_id=key, source_path=name,
                           locator=dict(path=str(payload), format='csv', json_container=container),
                           schema_id=key, evidence=[evidence], decoded_size_bytes=len(original))
                      for key, container, evidence in [
                          ('variables', name, name[:-4] + '.variables.json'),
                          ('provenance', 'request', name + '.sidecar.json')]]
            self.assertIsNone(m.native_layout(45, tables[1]['locator'], ['other.csv.sidecar.json'])[1])
            fields = {'variables': ['filings_avg', 'month_filings'], 'provenance': ['Accept', 'User-Agent']}
            job = dict(version=m.JOB_VERSION, work_id='measurement:test', input_signature='input',
                       receipt_path=str(root/'receipt.json'), ledger_path=str(root/'ledger.sqlite'),
                       budget_epoch='test', temporary_directory=tmp, configuration={'max_bytes': 0},
                       group=dict(row=45, group_id='test', plan_fingerprint='legacy', tables=tables,
                                  schema_fields=fields, field_names=fields['variables']))
            ledger = m.MeasurementLedger(job['ledger_path'], 'test')
            ledger.configure(job['configuration'])
            ledger.close()
            path = root/'job.json'
            path.write_text(json.dumps(job))
            receipt_path = Path(job['receipt_path'])
            receipt_path.write_text(json.dumps(dict(plan_fingerprint='legacy', state='failed', attempts=1,
                                                    measurements=[], reason='Payload header differs')))
            def no_probe(*args):
                self.fail('A documentary layout should not consume a payload probe')
            result = run_group_job(path, run_probe=no_probe)
            self.assertTrue(result['complete'], result)
            self.assertEqual(result['budget']['samples_attempted'], 0)
            receipt = json.loads(receipt_path.read_text())
            predictions = list(m._group_predictions(receipt))
            self.assertEqual([p['schema_id'] for p in predictions], list(fields))
            self.assertTrue(all(p['native_fallback'] and p['low_bytes'] is None and
                                p['evidence_label'] == 'Unknown' for p in predictions))
            self.assertIn('not a verified full physical CSV header', predictions[0]['basis'])
            self.assertIn('Request provenance', predictions[1]['basis'])
            self.assertEqual(payload.read_bytes(), original)
            self.assertEqual(json.loads(path.read_text())['group']['schema_fields'], fields)
            self.assertTrue(run_group_job(path, run_probe=no_probe)['reused_completed'])
            self.assertEqual(json.loads(receipt_path.read_text())['attempts'], 2)


if __name__ == '__main__':
    unittest.main()
