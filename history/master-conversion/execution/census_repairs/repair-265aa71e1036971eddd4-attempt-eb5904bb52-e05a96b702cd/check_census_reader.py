import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import substancenet_census_measurements as m
from substancenet_census_worker_measurement import run_group_job


class PipeTextMeasurement(unittest.TestCase):
    def test_multiline_header_and_receipt_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'crosswalk.txt'
            data = '\ufeff"STATEFP\n(INCITS38)"|NAME|FLAG\n09|"Town, with | pipe"|0\n01||S\n'.encode()
            path.write_bytes(data)
            fields = ['STATEFP\n(INCITS38)', 'NAME', 'FLAG']
            table = dict(row=1, asset_id='a', table_id='t', source_path=path.name,
                         input_fingerprint='native', schema_id='s', locator=dict(path=str(path), format='txt'),
                         sampling={'delimiter': None}, row_count=2, row_count_evidence='Recorded',
                         decoded_size_bytes=len(data), physical_size_bytes=len(data))
            group = dict(row=1, group_id='g', plan_fingerprint='p', primary_table_id='t',
                         field_names=fields, tables=[table], primary_bytes=1024, primary_records=10,
                         refinement_bytes=2048, refinement_records=20)
            config = dict(python='/home/substancenet/substancenet-parquet/bin/python',
                          max_bytes=4096, max_samples=4, max_seconds=30, reserve_bytes=0,
                          temporary_peak_bytes=1048576)
            job = dict(version=m.JOB_VERSION, group=group, configuration=config, input_signature='p',
                       work_id='measurement:g', temporary_directory=tmp, budget_epoch='test',
                       ledger_path=str(root/'ledger.sqlite'), receipt_path=str(root/'receipt.json'))
            ledger = m.MeasurementLedger(job['ledger_path'], 'test')
            ledger.configure(config)
            ledger.close()
            job_path = root/'job.json'
            job_path.write_text(json.dumps(job))
            calls = []

            def probe(argv, cancelled, deadline):
                calls.append(argv)
                env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', ARROW_NUM_THREADS='1')
                result = json.loads(subprocess.check_output(argv, env=env, timeout=20))
                directory = json.loads(Path(argv[-1]).read_text())['directory']
                code = ('import sys,pyarrow.parquet as pq; '
                        'assert list(pq.ParquetFile(sys.argv[1]).read(use_threads=False).to_pydict().values()) == '
                        '[["09","01"],["Town, with | pipe",""],["0","S"]]')
                subprocess.run([argv[0], '-c', code, str(Path(directory)/'sample.parquet')],
                               env=env, check=True, timeout=20)
                self.assertEqual(result['source_field_names'], fields)
                self.assertEqual(result['sample_input_bytes'], len(data))
                self.assertEqual(result['sample_rows'], 2)
                self.assertTrue(result['complete_input'])
                return result

            result = run_group_job(job_path, run_probe=probe)
            self.assertTrue(result['complete'], result)
            completed_calls = len(calls)
            self.assertGreaterEqual(completed_calls, 1)
            self.assertLessEqual(completed_calls, 2)  # At most one planned refinement.
            self.assertTrue(run_group_job(job_path, run_probe=probe)['reused_completed'])
            self.assertEqual(len(calls), completed_calls)


if __name__ == '__main__':
    unittest.main()
