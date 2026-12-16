"""Offline exact-dispatch regression tests using the native journal and registry."""
from contextlib import redirect_stdout
import fcntl
import io
import json
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import substancenet_master_batch as batch
import substancenet_master_coverage as coverage
import substancenet_master_data as data
import substancenet_master_dispatch as dispatch
import test_master_coverage as fixtures


class ReceiptScope(unittest.TestCase):
    def setUp(self):
        f = self.f = fixtures.FileCoverageTests()
        f.setUp()
        self.addCleanup(f.tearDown)
        self.work = f.work
        self.output = self.work / 'row-03-csv-batch'
        self.source = self.work / 'inputs/input.csv'
        self.source.write_bytes(b'code\n001\n')
        f.asset('A', format='csv')
        for name in ('first', 'other', 'next'):
            f.table(name, 'A')
        f.catalog.execute("""UPDATE records SET payload=json_set(payload,'$.format','csv') WHERE catalog='tables'""")
        f.catalog.execute('CREATE INDEX records_identity ON records(catalog,identity)')
        f.finish_catalog()
        f.journal.close()
        self.enterContext(patch.dict(os.environ))
        os.environ.pop('SUBSTANCENET_DEFERRED_TABLES', None)
        os.environ.pop('SUBSTANCENET_MASTER_SUPERVISOR_PID', None)
        self.enterContext(patch.object(data, '_arrow', return_value=(SimpleNamespace(__version__='fixture'), None, None)))

    def ready(self, name):
        # Create durable worker metadata without depending on the physical Parquet codec.
        descriptor = data._normalize_descriptor(dict(
            lineage=dict(level='direct_record_field'), source_row=3, source_occurrence_id='A', table_id=name, schema_id='schema-' + name,
            artifact=dict(asset_id='A', path=str(self.source), sha256=data._file_digest(self.source)),
            reader=dict(format='csv', encoding='utf-8', delimiter=',', header_records=1),
            fields=[dict(field_id='F', native_name='code', native_position=1)]))
        request = data._digest(descriptor)
        fingerprint = data._digest(dict(request_fingerprint=request, input_sha256=descriptor['artifact']['sha256']))
        directory = self.output / name
        directory.mkdir(parents=True)
        member = directory / 'test.parquet'
        member.write_bytes(b'fixture')
        manifest = dict(schema_version=data.SCHEMA_VERSION, state='complete', descriptor=descriptor,
            master_table_id=descriptor['master_table_id'], request_fingerprint=request, build_fingerprint=fingerprint,
            row_count=1, field_count=1, record_identity=data._record_identity(descriptor),
            implementation=data._reader_implementation('csv'), disposition='converted',
            manifest_path=name + '/TABLE.json', data_files=[dict(relative_path=name + '/test.parquet',
                size=member.stat().st_size, sha256=data._file_digest(member), row_count=1)])
        data._write_json(self.output / manifest['manifest_path'], manifest)
        return data._write_ready(self.output, manifest, self.source, data._stat_identity(self.source), [request])

    def dispatch(self, ids=(), *, stop=False, **selection):
        # Use the real planner and callbacks. Substitute only the worker pool.
        self.planned = []
        def pool(groups, *, on_event, **kwargs):
            for group in groups:
                for job in group['jobs']:
                    name = job['task_id']
                    self.planned.append(name)
                    on_event(dict(event='chunk_admitted', tasks=[name], pid=1, chunk_id='c'))
                    on_event(dict(event='task_started', task_id=name, pid=1, chunk_id='c'))
                    on_event(dict(event='task_result', task_id=name, state='output_written',
                                  ready_receipt=self.ready(name), rows=1, bytes_written=7,
                                  manifest=name + '/TABLE.json'))
            return dict(stopped=stop, interrupted_groups=0, resource_deferred=0)
        with redirect_stdout(io.StringIO()), patch.object(dispatch, 'run_process_pool', pool):
            return dispatch.run(self.work, self.work, table_ids=ids, **selection)

    def test_warm_scoped_retry_avoids_global_recovery_and_unrelated_rows(self):
        (self.work / 'unrelated-batch/_ready').mkdir(parents=True)
        self.dispatch(['first'])
        before = (self.output / 'first/TABLE.json').read_bytes()
        # Simulate the post-conversion coverage refresh and a different exact selection.
        self.assertEqual(coverage.collect_file_coverage(self.work, force=True)['state'], 'measured')
        with patch.object(data.MasterCommitCoordinator, 'recover_ready',
                          side_effect=AssertionError('Repeated global READY scan')), \
             patch.object(dispatch, '_ready_names', wraps=dispatch._ready_names) as names, \
             patch.object(batch, 'selected_table', wraps=batch.selected_table) as selected:
            result = self.dispatch(['next'])
        self.assertEqual({call.args[0] for call in names.call_args_list}, {self.output / '_ready'})
        self.assertEqual([call.args[0]['table_id'] for call in selected.call_args_list], ['next'])
        self.assertEqual(result['invocation']['validated_tables'], 1)
        self.assertEqual(self.planned, ['next'])
        self.assertEqual((self.output / 'first/TABLE.json').read_bytes(), before)
        tables = json.loads((self.work / 'conversion-source-map.json').read_text())['tables']
        self.assertEqual([t['table_id'] for t in tables], ['first', 'next'])
        self.dispatch(['next'])
        self.assertEqual(self.planned, [])

    def test_fresh_unjournalled_pointer_recovers_before_retry(self):
        self.dispatch(['first'])
        self.ready('next')
        with patch.object(data, '_load_ready', wraps=data._load_ready) as recovery:
            result = self.dispatch(['next'])
        self.assertEqual(result['invocation']['recovered_tables'], 1)
        self.assertEqual(recovery.call_count, 1)
        self.assertEqual(self.planned, [])

    def test_busy_target_cannot_start_warm_workers(self):
        self.dispatch(['first'])
        with (self.output / '_coordinator.lock').open('a+b') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):
                self.dispatch(['next'])
            self.assertEqual(self.planned, [])
            self.assertFalse((self.output / 'next').exists())
        self.dispatch(['next'])
        self.assertEqual(self.planned, ['next'])

    def test_concurrent_pointer_in_existing_root_never_becomes_a_clean_hit(self):
        private = self.work / 'private-staging' / self.output.name
        private.mkdir(parents=True)
        self.dispatch(['first'])
        ready = self.ready
        def concurrent(name):
            with patch.object(self, 'output', private):
                ready('other')
            return ready(name)
        with patch.object(self, 'ready', concurrent):
            self.dispatch(['next'])
        self.assertEqual(self.dispatch(['other'])['invocation']['recovered_tables'], 1)
        self.assertEqual(self.planned, [])

    def test_unexpected_pointer_in_busy_destination_survives_checkpoint(self):
        self.dispatch(['first'])
        ready = self.ready
        def concurrent(name):
            ready('other')
            return ready(name)
        with patch.object(self, 'ready', concurrent):
            self.dispatch(['next'])
        self.assertEqual(self.dispatch(['other'])['invocation']['recovered_tables'], 1)
        self.assertEqual(self.planned, [])

    def test_pointer_arriving_after_output_unlock_forces_recovery(self):
        self.dispatch(['first'])
        close = data.MasterCommitCoordinator.close
        def release(coordinator):
            close(coordinator)
            self.ready('other')
        with patch.object(data.MasterCommitCoordinator, 'close', release):
            self.dispatch(['next'])
        self.assertEqual(self.dispatch(['other'])['invocation']['recovered_tables'], 1)
        self.assertEqual(self.planned, [])

    def test_new_private_root_and_moved_journal_invalidate_checkpoint(self):
        self.dispatch(['first'])
        self.output = self.work / 'private-staging' / self.output.name
        self.ready('next')
        result = self.dispatch(['next'])
        self.assertEqual(result['invocation']['recovered_tables'], 1)
        self.assertEqual(self.planned, [])
        log = self.work / 'row-03-csv-jobs.jsonl'
        prior = log.rename(log.with_suffix('.prior'))
        log.write_bytes(prior.read_bytes())
        check = data.MasterCommitCoordinator.recover_ready
        with patch.object(data.MasterCommitCoordinator, 'recover_ready', autospec=True, side_effect=check) as scan:
            self.dispatch(['next'])
            self.assertEqual(scan.call_count, 2)
            self.assertEqual(self.planned, [])
            self.dispatch(['next'])
            self.assertEqual(scan.call_count, 2)

    def test_interruption_between_commit_and_journal_with_live_wal(self):
        self.dispatch(['first'])
        journal = dispatch.BatchJournal(self.work)
        self.addCleanup(journal.close)
        journal.record('row-03-csv', 'first', 'output_written')
        result = self.dispatch(['first'])
        self.assertEqual(result['invocation']['recovered_tables'], 1)
        self.assertEqual(self.planned, [])

    def test_pending_promotion_keeps_recovery_when_only_ready_body_appears(self):
        self.dispatch(['first'])
        self.ready('next')
        body = self.output / 'next/READY.json'
        temporary = body.with_name('pending')
        body.rename(temporary)
        self.dispatch(['first'])
        self.assertNotIn('recovery_stamp', json.loads((self.work / 'progress.json').read_bytes()))
        temporary.rename(body)
        result = self.dispatch(['next'])
        self.assertEqual(result['invocation']['recovered_tables'], 1)
        self.assertEqual(self.planned, [])

    def test_exact_selection_preserves_order_deferral_and_retry_guards(self):
        journal = dispatch.BatchJournal(self.work)
        try:
            for name in ('first', 'other'):
                journal.record('row-03-csv', name, 'failed', message='bad shape')
        finally:
            journal.close()
        deferred = self.work / 'deferred.json'
        deferred.write_text('["other"]')
        with patch.dict(os.environ, SUBSTANCENET_DEFERRED_TABLES=str(deferred)):
            self.dispatch(['other', 'next', 'first', 'first'], retry_failed=True)
            self.assertEqual(self.planned, ['first'])
        self.dispatch(['next', 'other'], retry_failed=True)
        self.assertEqual(self.planned, ['other'])
        self.dispatch(['next', 'other', 'first'], pending_only=True)
        self.assertEqual(self.planned, ['next'])

    def test_changed_registry_recovered_and_moved_manifest_republished(self):
        self.dispatch(['first'])
        with data._connect_registry(self.output) as db:
            db.execute('DELETE FROM materializations')
        db.close()
        with patch.object(data, '_load_ready', wraps=data._load_ready) as recovery:
            self.dispatch(['first'])
        self.assertEqual(recovery.call_count, 1)
        public = self.output / 'MANIFEST.json'
        public.rename(self.output / 'prior.json')
        self.dispatch(['first'])
        self.assertTrue(public.is_file())

    def test_broad_stop_and_bad_ready_keep_recovery_path(self):
        self.dispatch(['first'])
        original = data.MasterCommitCoordinator.recover_ready
        with patch.object(data.MasterCommitCoordinator, 'recover_ready', autospec=True, side_effect=original) as checks, \
             patch.object(data, '_load_ready', wraps=data._load_ready) as recovery:
            self.dispatch(stop=True, limit=0)
            self.dispatch(['first'])
            (self.work / 'progress.json').write_text('unreadable')
            self.dispatch(['first'])
            self.assertEqual(checks.call_count, 3)
            self.assertEqual(recovery.call_count, 0)  # known accepted pointers
        (self.output / '_ready' / 'bad.json').write_text('incomplete')
        with patch.object(data, '_load_ready', wraps=data._load_ready) as recovery:
            for _ in range(2):
                self.dispatch(['first'])
                issues = json.loads((self.work / 'progress.json').read_text())['issues']
                self.assertTrue(any(i.get('state') == 'recovery_error' for i in issues))
            self.assertEqual(recovery.call_count, 2)
