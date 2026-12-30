"""Exercise deterministic admission with actual workers and retained local CSV bytes."""
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
import unittest
from unittest.mock import patch

import substancenet_master_coverage as coverage
import substancenet_master_data as data
import substancenet_master_dispatch as dispatch
import substancenet_master_spot as spot
import test_master_dispatch as fixtures
from substancenet_master_parallel import BatchJournal, DEFAULT_DISK_RESERVE, MIB


class DeterministicDrain(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CensusDispatchTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        self.work = self.fixture.work
        self.assets = {}
        # Do not inherit owner controls, production grants or external cache paths.
        for name in ('SUBSTANCENET_DEFERRED_TABLES', 'SUBSTANCENET_CACHE_OBJECTS',
                     'SUBSTANCENET_RELEASE_TOKEN', 'OPENAI_API_KEY'):
            os.environ.pop(name, None)

    def table(self, row=3, **kwargs):
        table, asset = self.fixture.add_table(row, **kwargs)
        table['row'] = row
        self.assets[table['table_id']] = asset
        with self.fixture.catalog as db:
            db.execute("UPDATE records SET payload=? WHERE catalog='tables' AND identity=?",
                       (json.dumps(table), table['table_id']))
        return table['table_id']

    def measured(self):
        snapshot = coverage.collect_file_coverage(self.work, force=True)
        self.assertEqual(snapshot['state'], 'measured', snapshot)
        return snapshot

    def drain(self, **options):
        self.measured()
        with redirect_stdout(io.StringIO()):
            return dispatch.run(self.fixture.repo, self.work, drain=True,
                workers=options.pop('workers', 3), heartbeat_seconds=0.02,
                resource_sampler=options.pop('resource_sampler', fixtures.ample_resources),
                **options)

    def mapping(self):
        entries = json.loads((self.work / 'conversion-source-map.json').read_text())['tables']
        self.assertEqual(len({e['table_id'] for e in entries}), len(entries))
        return {e['table_id']: e for e in entries}

    def test_one_launch_finishes_more_than_sixteen_then_switches_source(self):
        tasks = [self.table(rows=20+i) for i in range(19)] + [self.table(8), self.table(8)]
        events = []
        record = BatchJournal.record

        def log(journal, family, task_id, state, **details):
            events.append((family, task_id, state))
            return record(journal, family, task_id, state, **details)

        with patch.object(BatchJournal, 'record', log):
            result = self.drain()
        self.assertEqual(result['exit_code'], 0)
        self.assertEqual(result['invocation']['validated_tables'], len(tasks))
        self.assertEqual(result['invocation']['drain']['families'], 2)
        self.assertEqual(result['invocation']['quality']['pilots'], 2)
        self.assertEqual(result['invocation']['quality']['spot_checks'], 2)
        active, visits = set(), []
        for family, task, state in events:
            if state == 'planned':
                if not visits or visits[-1] != family:
                    self.assertFalse(active)
                    visits.append(family)
                active.add(task)
            if state == 'validated':
                active.remove(task)
        self.assertFalse(active)
        self.assertCountEqual(visits, ['row-03-csv', 'row-08-csv'])
        with fixtures.open_journal(self.work) as journal:
            for family in visits:
                admitted = [task for f, task, state in events if family == f and state == 'planned']
                checks = [journal.get(family, task)['batch_check'] for task in admitted]
                self.assertTrue(all(check['passed'] for check in checks))
                self.assertEqual(checks[0]['sample'], 'pilot')
                spot = min(admitted[1:], key=lambda task: hashlib.sha256(task.encode()).digest())
                self.assertEqual([task for task, check in zip(admitted, checks)
                                  if check.get('sample') == 'spot'], [spot])
                self.assertLess(events.index((family, admitted[0], 'validated')),
                                events.index((family, admitted[1], 'planned')))
        links = self.mapping()
        self.assertEqual(set(links), set(tasks))
        for task, link in links.items():
            self.assertTrue(link['record_namespace'])
            self.assertEqual(link['source_occurrence_id'], self.assets[task]['asset_id'])
            self.assertEqual(link['retained_source_reference'], self.assets[task]['evidence_reference'])
            self.assertTrue((self.work / link['output_root'] / link['manifest']).is_file())
        for task in (tasks[0], tasks[-1]):
            interface = data.MasterInterface(self.work / links[task]['output_root'])
            record = next(interface.scan(task)).to_pylist()[0]
            self.assertEqual((record['code'], record['value']), ('0000000', 'Peña-0'))
            trace = interface.trace(record[data.RECORD_ID_COLUMN], task + '-code')
            self.assertEqual(trace['artifact']['source_path'], self.assets[task]['evidence_reference'])
        self.assertEqual(self.measured()['files']['completed'], len(tasks))
        parquet = {p: data._stat_identity(p) for p in self.work.rglob('*.parquet')}
        self.assertEqual(len(parquet), len(tasks))
        map_path = self.work / 'conversion-source-map.json'
        before = data._stat_identity(map_path)
        with patch.object(data, '_load_ready', side_effect=AssertionError('Reopened accepted output')):
            repeated = self.drain()
        self.assertEqual(repeated['invocation']['validated_tables'], 0)
        self.assertEqual(repeated['parallel']['workers_spawned'], 0)
        self.assertEqual(repeated['invocation']['source_map']['state'], 'unchanged')
        self.assertEqual(data._stat_identity(map_path), before)
        self.assertTrue(all(data._stat_identity(p) == v for p, v in parquet.items()))

    def test_only_unambiguous_canonical_readers_are_admitted(self):
        self.table(3)
        self.table(6, fmt='unsupported')
        self.table(7)
        ordinary = self.table(8)
        discover = dispatch.discover_configurations

        def synthetic_bindings(*args, **kwargs):
            routes = discover(*args, **kwargs)
            duplicate = next(c for c in routes if c['source_row'] == 3)
            routes = [dict(c, family='example-private-pilot') if c['source_row'] == 7 else c
                      for c in routes]
            return routes + [dict(duplicate, family='conflicting-csv-reader')]

        with patch.object(dispatch, 'discover_configurations', synthetic_bindings):
            result = self.drain()
        self.assertEqual(set(self.mapping()), {ordinary})
        self.assertEqual(result['invocation']['drain']['families'], 1)
        self.assertEqual(result['invocation']['drain']['ambiguous'], 1)
        self.assertEqual(self.measured()['tables']['pending'], 3)

    def test_mismatched_pilot_stays_held_across_restarts(self):
        affected = {self.table(3) for _ in range(3)}
        other = self.table(8)
        source_prefix = spot._source_prefix

        def inconsistent_source(receipt, reader):
            if receipt['table_id'] in affected:
                return [['0000000', 'Unexpected source value']]
            return source_prefix(receipt, reader)

        with patch.object(spot, '_source_prefix', inconsistent_source):
            result = self.drain()
        self.assertEqual(result['invocation']['held_tables'], 1)
        self.assertEqual(result['invocation']['quality']['mismatches'], 1)
        self.assertEqual(result['invocation']['drain']['pilot_deferred'], 2)
        self.assertEqual(set(self.mapping()), {other})
        repeated = self.drain()
        self.assertEqual(repeated['parallel']['workers_spawned'], 0)
        self.assertEqual(set(self.mapping()), {other})
        with fixtures.open_journal(self.work) as journal:
            receipts = [journal.get('row-03-csv', task) for task in affected]
            held, = [receipt for receipt in receipts if receipt]
            self.assertEqual((held['state'], held['hold_kind']), ('held', 'quality_check'))
            self.assertFalse(held['batch_check']['passed'])

    def test_existing_decisions_and_deferred_work(self):
        failed, held, deferred, supporting, linked, ordinary, retry = [self.table() for _ in range(7)]
        family = 'row-03-csv'
        self.fixture.seed(family, failed, 'failed', 'Reader failed on malformed data')
        self.fixture.seed(family, held, 'held', 'Requires owner clarification')
        with fixtures.open_journal(self.work) as journal:
            original = [journal.get(family, t) for t in [failed, held]]
            journal.record(family, retry, 'held', hold_kind='resource', message='Earlier low space')
            journal.record('row-03-csv-private-unresolved', 'private-only', 'validated',
                           output_root='private-staging/example', manifest='private/TABLE.json')
        deferred_path = self.work / 'deferred.json'
        deferred_path.write_text(json.dumps([deferred]))
        os.environ['SUBSTANCENET_DEFERRED_TABLES'] = str(deferred_path)
        evidence = [dict(table_id=supporting, state='non_data_reference'),
                    dict(table_id=linked, state='candidate', output_root='accepted',
                         manifest='retained/TABLE.json', physical_status='retained_output_candidate')]
        (self.work / 'output-reconciliation.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in evidence))
        result = self.drain()
        self.assertEqual(result['invocation']['validated_tables'], 2)
        self.assertEqual(set(self.mapping()), {ordinary, retry})
        with fixtures.open_journal(self.work) as journal:
            self.assertEqual(original, [journal.get(family, t) for t in [failed, held]])
            for task in (deferred, supporting, linked):
                self.assertIsNone(journal.get(family, task))
        final = self.measured()['tables']
        self.assertEqual(final['direct_output_links'], 1)
        self.assertEqual(final['non_data_references'], 1)

    def test_oversized_group_does_not_block_smaller_work(self):
        # A gzip group reserves 512 MiB. Small CSV groups reserve 128 MiB.
        large = self.table(6, fmt='csv.gz')
        small = self.table(8)

        def constrained(work, pids):
            return dict(fixtures.ample_resources(work, pids),
                        disk_free_bytes=DEFAULT_DISK_RESERVE + 200 * MIB)

        result = self.drain(resource_sampler=constrained)
        self.assertEqual(result['parallel']['resource_deferred'], 1)
        self.assertEqual(result['invocation']['failed_tables'], 0)
        self.assertEqual(set(self.mapping()), {small})
        self.assertEqual(self.measured()['tables']['pending'], 1)
        resumed = self.drain()
        self.assertEqual(resumed['invocation']['validated_tables'], 1)
        self.assertEqual(set(self.mapping()), {small, large})

    def test_stop_during_first_family_blocks_the_next_family(self):
        tasks = {self.table(3), self.table(8)}
        marker = self.work / 'parallel_controls.json'
        record = BatchJournal.record

        def stop_after_validation(journal, family, task_id, state, **details):
            receipt = record(journal, family, task_id, state, **details)
            if state == 'validated':
                marker.write_text(json.dumps({'action': 'stop'}))
            return receipt

        with patch.object(BatchJournal, 'record', stop_after_validation):
            result = self.drain()
        self.assertTrue(result['parallel']['stopped'])
        self.assertEqual(result['invocation']['drain']['families'], 1)
        self.assertEqual(len(self.mapping()), 1)
        self.assertEqual(self.measured()['tables']['pending'], 1)
        marker.write_text(json.dumps({'action': 'run'}))
        resumed = self.drain()
        self.assertEqual(resumed['invocation']['validated_tables'], 1)
        self.assertEqual(set(self.mapping()), tasks)

    def test_restart_before_output_written_restores_the_source_mapping(self):
        task = self.table(3)
        self.drain()
        original = self.mapping()[task]
        parquet, = self.work.rglob('*.parquet')
        before = data._stat_identity(parquet)
        family = 'row-03-csv'
        # Recreate the pre-result journal. The worker's READY receipt still
        # exists but no source fields have reached the job journal.
        with fixtures.open_journal(self.work) as journal:
            check = journal.get(family, task)['batch_check']
            del check['passed']
            with journal.connection:
                journal.connection.execute('DELETE FROM jobs WHERE family=? AND task_id=?', (family, task))
            journal.record(family, task, 'running', batch_check=check)
        result = self.drain()
        self.assertEqual(result['invocation']['recovered_tables'], 1)
        self.assertEqual(result['invocation']['validated_tables'], 0)
        self.assertEqual(result['parallel']['workers_spawned'], 0)
        self.assertEqual(self.mapping()[task], original)
        self.assertEqual(data._stat_identity(parquet), before)
        with fixtures.open_journal(self.work) as journal:
            restored = journal.get(family, task)
            self.assertTrue(restored['batch_check']['passed'])
            self.assertEqual(restored['source_path'], self.assets[task]['evidence_reference'])

    def test_stop_scoped_resume_and_recovery_between_registry_and_journal(self):
        first, other = self.table(3), self.table(8)
        marker = self.work / 'parallel_controls.json'
        marker.write_text(json.dumps({'action':'stop'}))
        result = self.drain()
        self.assertTrue(result['parallel']['stopped'])
        self.assertEqual(result['parallel']['workers_spawned'], 0)
        self.assertEqual(json.loads(marker.read_text()), {'action':'stop'})
        marker.write_text(json.dumps({'action':'run'}))
        resumed = self.drain(source_rows=[3])
        self.assertEqual(resumed['invocation']['validated_tables'], 1)
        self.assertEqual(set(self.mapping()), {first})
        path, = self.work.rglob('*.parquet')
        original = data._stat_identity(path)
        with fixtures.open_journal(self.work) as journal:
            journal.record('row-03-csv', first, 'interrupted',
                           message='Synthetic interruption before journal finalization')
        second = self.drain()
        self.assertEqual(second['invocation']['recovered_tables'], 1)
        self.assertEqual(second['invocation']['validated_tables'], 1)
        self.assertEqual(set(self.mapping()), {first, other})
        self.assertEqual(data._stat_identity(path), original)
        self.assertEqual(self.measured()['files']['completed'], 2)


if __name__ == '__main__':
    unittest.main()
