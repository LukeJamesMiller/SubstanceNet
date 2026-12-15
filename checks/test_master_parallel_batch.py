"""Real-process checks for overlap, single-flight restoration and cheap resume."""
from contextlib import contextmanager, redirect_stdout
import hashlib
import io
import json
import multiprocessing
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import substancenet_master_batch as batch
import substancenet_master_data as data
from substancenet_master_catalog import RestorationIndex, VerifiedFileCache, canonical
from substancenet_master_parallel import BatchJournal, GIB, ParallelControls, coordinator_lock, sample_resources


def one_cpu_resources(work, pids):
    report = sample_resources(work, pids)
    report.update(available_bytes=16 * GIB, disk_free_bytes=64 * GIB,
                  effective_cpu_cores=1.0, cgroup_cpu_max='100000 100000')
    return report


def no_disk_resources(work, pids):
    report = one_cpu_resources(work, pids)
    report['disk_free_bytes'] = 2 * GIB
    return report


def restore_shared_input(directory, counter, payload, started, result):
    """A real process tries to open the same exact content under another key."""
    started.wait(10)
    cache = VerifiedFileCache(directory, minimum_free_bytes=0)
    checksum = hashlib.sha256(payload).hexdigest()

    @contextmanager
    def source():
        with open(counter, 'a', encoding='ascii') as stream:
            stream.write(str(os.getpid()) + '\n')
        time.sleep(0.3)
        yield io.BytesIO(payload)

    try:
        path = cache.ingest('process:' + str(os.getpid()), source,
                            expected_sha256=checksum, expected_size=len(payload))
        result.put((os.getpid(), path.read_bytes() == payload))
    finally:
        cache.close()


class MasterParallelBatchTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='synthetic-master-batch-')
        self.root = Path(self.temporary.name)
        self.work = self.root / 'work'
        self.inputs = self.work / 'inputs'
        self.inputs.mkdir(parents=True)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.environment = mock.patch.dict(os.environ, {
            'SUBSTANCENET_MASTER_MAX_WORKERS': '8',
            'SUBSTANCENET_MASTER_REQUESTED_WORKERS': '2',
            'SUBSTANCENET_MASTER_PARALLEL_CONTROLS': str(self.work / 'parallel_controls.json'),
            'SUBSTANCENET_MASTER_OPERATION_ID': 'synthetic-real-process-operation'})
        self.environment.start()

    def tearDown(self):
        self.environment.stop()
        self.temporary.cleanup()

    def fixture(self, *, count=4, rows=60000, held=False, failed=False):
        cache = VerifiedFileCache(self.inputs / 'cache', minimum_free_bytes=0)
        index = RestorationIndex(self.inputs / 'restoration.sqlite3')
        catalog = sqlite3.connect(self.inputs / 'catalog.sqlite3')
        catalog.executescript('''
            CREATE TABLE records(catalog TEXT,ordinal INTEGER,identity TEXT,source_row INTEGER,
                asset_id TEXT,table_id TEXT,schema_id TEXT,payload TEXT,PRIMARY KEY(catalog,ordinal));
            CREATE INDEX identities ON records(catalog,identity);
            CREATE INDEX sources ON records(catalog,source_row);
        ''')
        for number in range(count):
            name = f'input-{number:03d}.csv'
            task = f'row-03-table-{number:03d}'
            source = 'snapshots/first-2025-12/row_03/' + name
            payload = ('code,value\n' + ''.join(f'{line:07d},{number}-{line % 11}\n' for line in range(rows))).encode()
            if failed and number == count - 1:
                payload += b'wrong,record,width\n'
            checksum = hashlib.sha256(payload).hexdigest()
            cache.ingest('artifact:' + checksum, lambda: io.BytesIO(payload),
                         expected_sha256=checksum, expected_size=len(payload))
            receipt = dict(receipt_id='receipt-' + str(number), path=source, sha256=checksum,
                size_bytes=len(payload), destination=dict(kind='git', commit='1' * 40, path=name))
            index.database.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?)',
                (receipt['receipt_id'], source, checksum, len(payload), 1, canonical(receipt)))
            asset = dict(asset_id='asset-' + str(number), evidence_reference=source, path=name,
                sha256=checksum, size_bytes=len(payload), format='csv', acquired=True,
                role='derived' if held and number == count - 2 else 'original')
            table = dict(table_id=task, asset_id=asset['asset_id'], schema_id='schema-' + str(number),
                format='csv', name=name, schema_complete=True,
                sampling=dict(encoding='utf-8', delimiter=','))
            schema = dict(schema_id=table['schema_id'], fields=[
                dict(field_id=task + '-code', name='code', position=0),
                dict(field_id=task + '-value', name='value', position=1)])
            for kind, identity, value in [('assets', asset['asset_id'], asset),
                    ('tables', task, table), ('schemas', schema['schema_id'], schema)]:
                catalog.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?,?)',
                    (kind, number, identity, 3, asset['asset_id'], task, table['schema_id'], json.dumps(value)))
        catalog.commit()
        index.database.commit()
        catalog.close()
        index.close()
        cache.close()

    def run_batch(self, **kwargs):
        with redirect_stdout(io.StringIO()):
            return batch.run(self.repo, self.work, source_row=3, workers=2,
                chunk_tables=1, resource_sampler=kwargs.pop('resource_sampler', one_cpu_resources),
                heartbeat_seconds=0.05, **kwargs)

    def test_real_csv_overlap_above_one_cpu_and_resume_without_payload_work(self):
        self.fixture()
        reports = []
        outcome = self.run_batch(progress_observer=reports.append)
        self.assertEqual(outcome['exit_code'], 0)
        self.assertEqual(outcome['converted_tables'], 4)
        self.assertEqual(outcome['records_written'], 240000)
        self.assertEqual(outcome['parallel']['workers_spawned'], 2)
        overlapping = [report for report in reports if len({worker['pid'] for worker in report['workers']
            if worker['activity'] == 'Resolve exact input and convert native table' and worker['state'] == 'running'}) >= 2]
        self.assertTrue(overlapping, 'No real distinct conversion worker PIDs overlapped')
        self.assertTrue(all(report['resources']['effective_cpu_cores'] == 1.0 for report in overlapping))
        self.assertTrue(all(report['operation_id'] == 'synthetic-real-process-operation' for report in reports))
        root = self.work / 'row-03-csv-batch'
        tables = data.MasterInterface(root).list_tables()
        self.assertEqual(len(tables), 4)
        files = sorted(root.glob('tables/*/*/*.parquet'))
        if not files:
            files = sorted(root.rglob('*.parquet'))
        identities = {str(path): (path.stat().st_size, path.stat().st_mtime_ns, path.stat().st_ino) for path in files}
        digest = data._file_digest

        def no_payload_hash(path):
            if str(path).endswith(('.csv', '.parquet')):
                raise AssertionError('Completed payload rehashed: ' + str(path))
            return digest(path)

        with mock.patch.object(data, '_file_digest', side_effect=no_payload_hash), \
             mock.patch.object(data, '_convert_text_table', side_effect=AssertionError('Completed CSV reconverted')):
            resumed = self.run_batch()
        self.assertEqual(resumed['parallel']['workers_spawned'], 0)
        self.assertEqual(resumed['converted_tables'], 4)
        self.assertEqual(resumed['records_written'], 240000)
        self.assertEqual(identities, {str(path): (path.stat().st_size, path.stat().st_mtime_ns, path.stat().st_ino) for path in files})
        self.assertEqual(json.loads((self.work / 'progress.json').read_text())['workers'], [])

    def test_held_and_failed_tasks_do_not_block_independent_success_or_disappear(self):
        self.fixture(count=4, rows=20, held=True, failed=True)
        outcome = self.run_batch()
        self.assertEqual((outcome['converted_tables'], outcome['held_tables'], outcome['failed_tables']), (2, 1, 1))
        self.assertEqual(outcome['exit_code'], 1)
        resumed = self.run_batch(pending_only=True)
        self.assertEqual((resumed['converted_tables'], resumed['held_tables'], resumed['failed_tables']), (2, 1, 1))
        self.assertEqual(resumed['parallel']['workers_spawned'], 0)
        progress = json.loads((self.work / 'progress.json').read_text())
        self.assertEqual(progress['counts']['concrete_conversion_exceptions'], 0)

    def test_resource_holds_retry_after_admission_improves(self):
        self.fixture(count=2, rows=10)
        held = self.run_batch(resource_sampler=no_disk_resources)
        self.assertEqual(held['held_tables'], 2)
        self.assertEqual(held['parallel']['workers_spawned'], 0)
        with sqlite3.connect(self.work / 'parallel_batches.sqlite3') as database:
            records = [json.loads(row[0]) for row in database.execute('SELECT payload FROM jobs')]
        self.assertTrue(all(record['hold_kind'] == 'resource' for record in records))
        resumed = self.run_batch(pending_only=True)
        self.assertEqual(resumed['converted_tables'], 2)
        self.assertEqual(resumed['held_tables'], 0)

    def test_existing_legacy_success_is_not_invalidated_by_scheduler_hash(self):
        self.fixture(count=1, rows=10)
        outcome = self.run_batch()
        root = self.work / 'row-03-csv-batch'
        journal_path = self.work / 'row-03-csv-jobs.jsonl'
        receipt = next(json.loads(line) for line in journal_path.read_text().splitlines()
                       if json.loads(line)['state'] == 'validated')
        legacy = {key: receipt[key] for key in ('task_id', 'manifest', 'state', 'rows')}
        legacy['implementation'] = {'reader_code_sha256': 'unknown-old-scheduler-whole-module-hash'}
        journal_path.write_text(json.dumps(legacy) + '\n' + json.dumps(dict(task_id=receipt['task_id'], state='running')) + '\n')
        for name in ('parallel_batches.sqlite3', 'parallel_batches.sqlite3-wal', 'parallel_batches.sqlite3-shm'):
            (self.work / name).unlink(missing_ok=True)
        for path in (root / '_ready').glob('*.json'):
            path.unlink()
        with mock.patch.object(data, '_convert_text_table', side_effect=AssertionError('Legacy success reconverted')):
            resumed = self.run_batch()
        self.assertEqual(resumed['parallel']['workers_spawned'], 0)
        self.assertEqual(resumed['records_written'], outcome['records_written'])
        journal = BatchJournal(self.work)
        try:
            saved = journal.get('row-03-csv', receipt['task_id'])
            self.assertEqual(saved['implementation'], legacy['implementation'])
            self.assertEqual(saved['state'], 'validated')
        finally:
            journal.close()

    def test_forced_journal_tail_preserves_evidence_and_allows_append_and_reimport(self):
        first = dict(task_id='complete-first', state='validated', rows=7, bytes_written=70)
        second = dict(task_id='complete-final', state='validated', rows=11, bytes_written=110)
        for complete in (True, False):
            with self.subTest(complete_json_without_newline=complete):
                work = self.work / ('complete-tail' if complete else 'partial-tail')
                work.mkdir()
                path = work / 'row-03-csv-jobs.jsonl'
                prefix = (json.dumps(first) + '\n').encode()
                tail = json.dumps(second).encode() if complete else b'{"task_id":"unfinished","message":"partial \xce'
                path.write_bytes(prefix + tail)
                with coordinator_lock(work):
                    journal = BatchJournal(work)
                    try:
                        if not complete:
                            with mock.patch.object(journal, '_preserve_incomplete_tail', side_effect=OSError('synthetic evidence write failure')):
                                with self.assertRaisesRegex(OSError, 'evidence write failure'):
                                    journal.import_existing()
                            self.assertEqual(path.read_bytes(), prefix + tail)
                        journal.import_existing()
                        self.assertEqual(path.read_bytes(), prefix + tail + b'\n' if complete else prefix)
                        evidence = list((work / '_journal_recovery').glob('*.partial'))
                        self.assertEqual(len(evidence), 0 if complete else 1)
                        if evidence:
                            self.assertEqual(evidence[0].read_bytes(), tail)
                            self.assertEqual(evidence[0].stat().st_mode & 0o777, 0o600)
                        journal.record('row-03-csv', 'subsequent-complete', 'validated', rows=13, bytes_written=130)
                        self.assertEqual(journal.totals()['records_written'], 31 if complete else 20)
                    finally:
                        journal.close()
                    # Reconstruct resume state from the repaired raw journal,
                    # rather than relying on the database's incremental cursor.
                    for name in ('parallel_batches.sqlite3', 'parallel_batches.sqlite3-wal', 'parallel_batches.sqlite3-shm'):
                        (work / name).unlink(missing_ok=True)
                    journal = BatchJournal(work)
                    try:
                        journal.import_existing()
                        self.assertEqual(journal.totals()['converted_tables'], 3 if complete else 2)
                        self.assertEqual(journal.totals()['records_written'], 31 if complete else 20)
                        self.assertEqual(journal.get('row-03-csv', 'complete-first')['rows'], 7)
                        self.assertEqual(journal.get('row-03-csv', 'subsequent-complete')['rows'], 13)
                        if complete:
                            self.assertEqual(journal.get('row-03-csv', 'complete-final')['rows'], 11)
                    finally:
                        journal.close()
                self.assertTrue(path.read_bytes().endswith(b'\n'))
                self.assertTrue(all(json.loads(line)['state'] == 'validated' for line in path.read_bytes().splitlines()))

    def test_shared_restore_reads_bytes_only_once_across_processes(self):
        context = multiprocessing.get_context('spawn')
        cache = self.root / 'shared-cache'
        counter = self.root / 'source-opens.txt'
        started, result = context.Event(), context.Queue()
        payload = b'exact preserved archive content\n' * 4096
        processes = [context.Process(target=restore_shared_input,
            args=(cache, counter, payload, started, result)) for _ in range(2)]
        for process in processes:
            process.start()
        started.set()
        answers = [result.get(timeout=20) for _ in processes]
        for process in processes:
            process.join(timeout=20)
            self.assertEqual(process.exitcode, 0)
        self.assertEqual(len({pid for pid, valid in answers if valid}), 2)
        self.assertEqual(len(counter.read_text().splitlines()), 1)
        result.close()

    def test_controls_respect_configured_ceiling_not_cpu_count_and_exclusive_coordinator(self):
        with mock.patch.dict(os.environ, {'SUBSTANCENET_MASTER_MAX_WORKERS': '12',
                                         'SUBSTANCENET_MASTER_REQUESTED_WORKERS': '10'}):
            self.assertEqual(ParallelControls(self.work).read()['requested_workers'], 10)
            with self.assertRaises(ValueError):
                ParallelControls(self.work, max_workers=13)
        with coordinator_lock(self.work):
            with self.assertRaisesRegex(RuntimeError, 'Another master batch coordinator'):
                with coordinator_lock(self.work):
                    self.fail('Concurrent coordinator acquired an active workspace')

    def test_sigterm_drains_workers_returns_interrupted_and_leaves_reusable_outputs(self):
        self.fixture(count=4, rows=200000)
        launcher = self.root / 'interrupt_fixture.py'
        launcher.write_text("import sys\nimport substancenet_master_batch as batch\n"
            "if __name__ == '__main__':\n"
            f"    result = batch.run({str(self.repo)!r}, {str(self.work)!r}, source_row=3, workers=2, "
            "chunk_tables=1, heartbeat_seconds=0.05, stop_grace_seconds=0.2)\n"
            "    sys.exit(result['exit_code'])\n")
        command = [sys.executable, str(launcher)]
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        pids, completed_before_stop = set(), 0
        try:
            deadline = time.monotonic() + 35
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    report = json.loads((self.work / 'progress.json').read_text())
                except (OSError, json.JSONDecodeError):
                    time.sleep(0.05)
                    continue
                pids.update(worker['pid'] for worker in report['workers'])
                completed_before_stop = report['counts'].get('converted_tables', 0)
                if completed_before_stop and report['resources']['active_workers']:
                    break
                time.sleep(0.05)
            self.assertIsNone(process.poll(), 'Fixture finished before interruption could exercise an active worker')
            self.assertGreater(completed_before_stop, 0)
            process.send_signal(signal.SIGTERM)
            stdout, stderr = process.communicate(timeout=30)
            self.assertEqual(process.returncode, 2, stderr + stdout)
            self.assertTrue(pids)
            self.assertTrue(all(not Path(f'/proc/{pid}').exists() for pid in pids), 'Orphan conversion process remains')
            final = json.loads((self.work / 'progress.json').read_text())
            self.assertEqual(final['workers'], [])
            self.assertGreaterEqual(final['counts']['converted_tables'], completed_before_stop)
            existing = {str(path): path.stat().st_mtime_ns for path in (self.work / 'row-03-csv-batch').rglob('*.parquet')}
            resumed = self.run_batch()
            self.assertEqual(resumed['converted_tables'], 4)
            self.assertEqual(existing, {path: Path(path).stat().st_mtime_ns for path in existing})
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()


if __name__ == '__main__':
    unittest.main()
