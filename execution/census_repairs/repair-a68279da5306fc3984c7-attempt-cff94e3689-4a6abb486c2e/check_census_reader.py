import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import substancenet_census_measurements as m
from substancenet_census_worker_measurement import run_group_job


class PersistedLayouts(unittest.TestCase):
    def test_legacy_jobs(self):
        from pyarrow import parquet
        from substancenet_census_analysis import _run_probe
        cases = [
            (1, 'national_gcn_test.txt', 'id|value\n001|0\n', ['id','value'], []),
            (33, 'sahie_test.txt', 'preamble\nid|value|\n001|0|\n', ['id','value',''], []),
            (42, '2025islandareas.txt', 'preamble\nCode,Code\n001,0\n', ['Code','Code'], []),
            (61, 'county-to-climdivs.txt', 'preamble\nid value\n001 0\n', ['id','value'], []),
            (2, 'co-est2020.csv', None, ['id'], ['co-est2020-dictionary.json']),
            (45, 'allstates_2020_2021.csv', None, ['id'], ['allstates.variables.json']),
            (37, 'est25all.txt', None, ['id'], []),
            (46, 'asr.txt', None, ['id'], []),
        ]
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            ledger = m.MeasurementLedger(root/'ledger', 'test')
            ledger.configure(dict(max_bytes=100000, max_samples=8, max_seconds=120))
            ledger.close()
            for row, name, content, fields, evidence in cases:
                with self.subTest(row=row):
                    path = root/name
                    if content is not None:
                        path.write_text(content)
                    table = dict(row=row, locator=dict(path=str(path), format=path.suffix[1:], json_container=name+'#variant' if row==46 else None), evidence=evidence,
                                 table_id=name, asset_id=name, source_path=name, schema_id='schema', input_fingerprint=name)
                    group = dict(row=row, group_id=name, plan_fingerprint=name, tables=[table], field_names=fields, primary_bytes=4096, primary_records=100)
                    receipt = root/(name+'.receipt.json')
                    job = dict(version=m.JOB_VERSION, group=group, work_id=name, input_signature=name, receipt_path=str(receipt), ledger_path=str(root/'ledger'), budget_epoch='test', temporary_directory=d, configuration=dict(temporary_peak_bytes=1024, python=sys.executable))
                    job_path = root/'job.json'
                    job_path.write_text(json.dumps(job))
                    calls = []
                    def probe(args, cancelled, deadline):
                        calls.append(1)
                        result = _run_probe(args, cancelled, deadline)
                        encoded = parquet.read_table(Path(args[-1]).parent/'sample.parquet')
                        self.assertEqual(json.loads(encoded.schema.metadata[b'source_field_names']), fields)
                        self.assertEqual([c.to_pylist()[0] for c in encoded.columns], ['001','0'] + ([''] if row==33 else []))
                        return result
                    result = run_group_job(job_path, run_probe=probe)
                    self.assertTrue(result['complete'], result['reason'])
                    prediction, = m._group_predictions(m._read_job_json(receipt))
                    self.assertEqual(prediction['evidence_label'], 'Measured' if content is not None else 'Unknown')
                    self.assertTrue(run_group_job(job_path, run_probe=probe)['reused_completed'])
                    self.assertEqual(len(calls), int(content is not None))


if __name__ == '__main__':
    unittest.main()
