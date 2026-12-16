"""Synthetic retained-byte regressions for broad conversion and cheap adoption."""

from contextlib import contextmanager, redirect_stdout
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock
import zipfile

import substancenet_master_batch as batch
import substancenet_master_data as data
import substancenet_master_dispatch as dispatch
import substancenet_master_sources as sources
from substancenet_master_reconcile import reconcile
from substancenet_master_catalog import RestorationIndex, VerifiedFileCache, canonical
from substancenet_master_parallel import (BatchJournal, GIB, MIB, PRIVATE_OUTPUT_MOUNT,
    ParallelControls, private_output_mount, sample_resources)


def ample_resources(work, pids):
    resources = sample_resources(work, pids)
    resources.update(available_bytes=16 * GIB, disk_free_bytes=64 * GIB,
                     effective_cpu_cores=1.0, cgroup_cpu_max='100000 100000')
    return resources


@contextmanager
def open_journal(work):
    journal = BatchJournal(work)
    try:
        yield journal
    finally:
        journal.close()


class CensusDispatchTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='synthetic-census-dispatch-')
        self.root = Path(self.temporary.name)
        self.repo, self.work = self.root / 'repo', self.root / 'work'
        self.repo.mkdir()
        self.inputs = self.work / 'inputs'
        self.inputs.mkdir(parents=True)
        self.catalog = sqlite3.connect(self.inputs / 'catalog.sqlite3')
        self.catalog.executescript('''
            CREATE TABLE records(catalog TEXT,ordinal INTEGER,identity TEXT,source_row INTEGER,
              asset_id TEXT,table_id TEXT,schema_id TEXT,payload TEXT,PRIMARY KEY(catalog,ordinal));
            CREATE INDEX records_identity ON records(catalog,identity);
            CREATE INDEX records_source ON records(catalog,source_row);
        ''')
        self.cache = VerifiedFileCache(self.inputs / 'cache', minimum_free_bytes=0)
        self.restoration = RestorationIndex(self.inputs / 'restoration.sqlite3')
        self.number = 0
        self.environment = mock.patch.dict(os.environ, {
            'SUBSTANCENET_MASTER_MAX_WORKERS': '8',
            'SUBSTANCENET_MASTER_REQUESTED_WORKERS': '8',
            'SUBSTANCENET_MASTER_PARALLEL_CONTROLS': str(self.work / 'parallel_controls.json'),
            'SUBSTANCENET_MASTER_OPERATION_ID': 'synthetic-census-dispatch'})
        self.environment.start()
        os.environ.pop('SUBSTANCENET_MASTER_SUPERVISOR_PID', None)
        os.environ.pop('SUBSTANCENET_MASTER_SUPERVISOR_START', None)

    def tearDown(self):
        self.environment.stop()
        self.catalog.close()
        self.cache.close()
        self.restoration.close()
        self.temporary.cleanup()

    def add_table(self, row, *, fmt='csv', role='original', rows=10,
                  private=False, alias=False, encoding='utf-8', omit_delimiter=False,
                  malformed=False):
        self.number += 1
        ordinal = self.number
        task = f'row-{row:02d}-table-{ordinal:024x}'
        name = f'input-{ordinal:03d}.{fmt}'
        if fmt == 'jsonl.gz':
            name = f'address-2020/part-{ordinal:06d}.jsonl.gz'
        source = (f'private-production/production-jobs/retained/row_{row:02d}/{name}' if private else
                  f'snapshots/first-2025-12/row_{row:02d}/{name}')
        asset_path = source if private else name
        raw = ('code,value\n' + ''.join(f'{index:07d},Peña-{index % 11}\n' for index in range(rows))).encode(encoding)
        if fmt == 'jsonl.gz':
            raw = ('\n'.join(json.dumps(values, ensure_ascii=False) for values in
                [['code', 'value']] + [[f'{index:07d}', f'Peña-{index % 11}'] for index in range(rows)]) + '\n').encode(encoding)
        if malformed:
            raw += b'wrong,record,width\n'
        payload = gzip.compress(raw, mtime=0) if fmt in {'csv.gz', 'jsonl.gz'} else raw
        if fmt == 'zip':
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
                archive.writestr('native.csv', raw)
            payload = buffer.getvalue()
        digest = hashlib.sha256(payload).hexdigest()
        self.cache.ingest('artifact:' + digest, lambda: io.BytesIO(payload),
                          expected_sha256=digest, expected_size=len(payload))
        retained = '/mnt/substancenet_data/' + source.removeprefix('private-production/') if private else source
        receipt = dict(receipt_id=f'receipt-{ordinal}', path=retained, sha256=digest,
            size_bytes=len(payload), destination=dict(kind='git', commit='1' * 40, path=name))
        self.restoration.database.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?)',
            (receipt['receipt_id'], retained, digest, len(payload), 1, canonical(receipt)))
        self.restoration.database.commit()
        asset = dict(asset_id=f'asset-{ordinal}', evidence_reference=source, path=asset_path,
            sha256=digest, size_bytes=len(payload), format=fmt, acquired=True, registered=True,
            role=role, logical_original=role == 'original')
        sampling = dict(encoding=encoding)
        if not omit_delimiter:
            sampling['delimiter'] = ','
        table = dict(table_id=task, asset_id=asset['asset_id'], schema_id=f'schema-{ordinal}',
            name='csv_profile' if alias else asset_path, format=fmt, schema_complete=True, sampling=sampling)
        if fmt == 'zip':
            table['archive_member'] = 'native.csv'
        schema = dict(schema_id=table['schema_id'], fields=[
            dict(field_id=task + '-code', name='code', position=0),
            dict(field_id=task + '-value', name='value', position=1)])
        for kind, identity, record in [('assets', asset['asset_id'], asset),
                ('tables', task, table), ('schemas', schema['schema_id'], schema)]:
            self.catalog.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?,?)',
                (kind, ordinal, identity, row, asset['asset_id'], task, table['schema_id'], json.dumps(record)))
        self.catalog.commit()
        return table, asset

    def run_dispatch(self, **kwargs):
        with redirect_stdout(io.StringIO()):
            return dispatch.run(self.repo, self.work, workers=4,
                resource_sampler=kwargs.pop('resource_sampler', ample_resources), heartbeat_seconds=0.03, **kwargs)

    def seed(self, family, task, state, message):
        journal = BatchJournal(self.work)
        try:
            journal.record(family, task, state, message=message, hold_kind='source_review' if state == 'held' else None)
        finally:
            journal.close()

    def test_cross_family_pool_admits_four_and_preserves_native_source_provenance(self):
        fixtures = [self.add_table(3, rows=45000),
            self.add_table(4, role='derived', rows=45000, alias=True, omit_delimiter=True, encoding='latin-1'),
            self.add_table(6, fmt='csv.gz', role='unclassified', rows=45000, private=True, omit_delimiter=True),
            self.add_table(8, fmt='zip', role='derived', rows=45000)]
        reports = []
        result = self.run_dispatch(progress_observer=reports.append)
        self.assertEqual(result['exit_code'], 0)
        self.assertEqual(result['invocation']['validated_tables'], 4)
        self.assertGreaterEqual(result['parallel']['peak_active_workers'], 4)
        self.assertEqual(result['parallel']['workers_spawned'], 4)
        overlap = [report for report in reports if len({worker['pid'] for worker in report['workers']
                   if worker['state'] == 'running'}) >= 4]
        self.assertTrue(overlap)
        self.assertTrue(all(report['resources']['effective_cpu_cores'] == 1.0 for report in overlap))
        self.assertEqual({worker['source_row'] for worker in overlap[0]['workers']}, {3, 4, 6, 8})
        journal = BatchJournal(self.work)
        try:
            for table, asset in fixtures:
                row = int(table['table_id'][4:6])
                family = batch.batch_family(row, gzip_only=table['format'] == 'csv.gz', zip_csv_only=table['format'] == 'zip')
                receipt = journal.get(family, table['table_id'])
                output = self.work / receipt['output_root']
                interface = data.MasterInterface(output)
                records = next(interface.scan(table['table_id'])).to_pylist()
                self.assertEqual((records[0]['code'], records[0]['value']), ('0000000', 'Peña-0'))
                trace = interface.trace(records[0][data.RECORD_ID_COLUMN], table['table_id'] + '-code')
                self.assertEqual(trace['artifact']['source_path'], asset['evidence_reference'])
                self.assertEqual(trace['source_occurrence_id'], asset['asset_id'])
                self.assertEqual(trace['source_provenance']['source_role'], asset['role'])
                self.assertEqual(trace['source_provenance']['logical_original'], asset['logical_original'])
                self.assertEqual(bool(trace['lineage_gaps']), asset['role'] != 'original')
                self.assertEqual(receipt['rows'], 45000)
        finally:
            journal.close()
        mapping = json.loads((self.work / 'conversion-source-map.json').read_text())
        self.assertEqual(len(mapping['tables']), 4)
        self.assertTrue(all(item['record_namespace'] and item['retained_source_reference'] for item in mapping['tables']))

    def test_capability_retries_old_role_and_metadata_errors_but_not_unchanged_parsing(self):
        derived, _ = self.add_table(3, role='derived')
        profile, _ = self.add_table(4, alias=True, omit_delimiter=True)
        broken, _ = self.add_table(6, role='unclassified', malformed=True)
        unchanged, _ = self.add_table(8, malformed=True)
        self.seed('row-03-csv', derived['table_id'], 'held', 'Requires source role or derivation reconciliation')
        self.seed('row-04-csv', profile['table_id'], 'failed', "KeyError: 'delimiter'")
        self.seed('row-06-csv', broken['table_id'], 'held', 'Requires source role or derivation reconciliation')
        self.seed('row-08-csv', unchanged['table_id'], 'failed', 'MasterDataError: logical record has 3 fields; expected 2')
        first = self.run_dispatch()
        self.assertEqual(first['invocation']['validated_tables'], 2)
        self.assertEqual(first['invocation']['failed_tables'], 1)
        journal = BatchJournal(self.work)
        try:
            corrected = journal.get('row-06-csv', broken['table_id'])
            self.assertEqual(corrected['conversion_capability'], batch.CENSUS_CONVERSION_CAPABILITY)
            self.assertEqual(corrected['state'], 'failed')
            self.assertNotIn('conversion_capability', journal.get('row-08-csv', unchanged['table_id']))
        finally:
            journal.close()
        with mock.patch.object(data, '_load_ready', side_effect=AssertionError('Accepted READY receipt re-read')):
            second = self.run_dispatch()
        self.assertEqual(second['parallel']['workers_spawned'], 0)
        self.assertEqual(second['invocation']['failed_tables'], 0)

    def test_exact_cms_bytes_convert_without_reproving_missing_upstream_receipts(self):
        profile, _ = self.add_table(18, role='derived', alias=True, omit_delimiter=True)
        positional, _ = self.add_table(18, fmt='jsonl.gz', role='derived')
        self.seed('row-18-csv', profile['table_id'], 'failed',
                  'ValueError: CMS profile does not identify a frozen external original')
        self.seed('row-18-csv', positional['table_id'], 'failed',
                  'ValueError: CMS frozen part identity or fields disagree with census')
        result = self.run_dispatch()
        self.assertEqual(result['invocation']['validated_tables'], 2)
        self.assertEqual(result['exit_code'], 0)
        interface = data.MasterInterface(self.work / 'row-18-csv-batch')
        for table in (profile, positional):
            first = next(interface.scan(table['table_id'])).to_pylist()[0]
            self.assertEqual((first['code'], first['value']), ('0000000', 'Peña-0'))
            trace = interface.trace(first[data.RECORD_ID_COLUMN], table['table_id'] + '-code')
            self.assertEqual(trace['source_provenance']['source_role'], 'derived')
            self.assertTrue(trace['lineage_gaps'])

    def test_pilot_adoption_preserves_existing_payload_namespace_and_output_root(self):
        table, _ = self.add_table(6, fmt='csv.gz', role='unclassified', omit_delimiter=True)
        with redirect_stdout(io.StringIO()):
            batch.run(self.repo, self.work, source_row=6, gzip_only=True, workers=1,
                private_unresolved_table=table['table_id'], resource_sampler=ample_resources,
                heartbeat_seconds=0.03)
        journal = BatchJournal(self.work)
        try:
            pilot = journal.get('row-06-gzip-private-unresolved', table['table_id'])
        finally:
            journal.close()
        original = self.work / pilot['output_root']
        manifest = json.loads((original / pilot['manifest']).read_text())
        files = {str(path): data._stat_identity(path) for path in original.rglob('*.parquet')}
        mismatched = dict(table, schema_id='another-census-schema')
        self.catalog.execute("UPDATE records SET payload=?,schema_id=? WHERE catalog='tables' AND identity=?",
            (json.dumps(mismatched), mismatched['schema_id'], table['table_id']))
        self.catalog.commit()
        rejected = self.run_dispatch()
        self.assertEqual(rejected['invocation']['adopted_tables'], 0)
        self.assertEqual(rejected['invocation']['held_tables'], 1)
        self.assertEqual(rejected['parallel']['workers_spawned'], 0)
        self.catalog.execute("UPDATE records SET payload=?,schema_id=? WHERE catalog='tables' AND identity=?",
            (json.dumps(table), table['schema_id'], table['table_id']))
        self.catalog.commit()
        result = self.run_dispatch()
        self.assertEqual(result['invocation']['adopted_tables'], 1)
        self.assertEqual(result['parallel']['workers_spawned'], 0)
        self.assertEqual(files, {str(path): data._stat_identity(path) for path in original.rglob('*.parquet')})
        journal = BatchJournal(self.work)
        try:
            adopted = journal.get('row-06-gzip', table['table_id'])
            self.assertEqual(adopted['output_root'], pilot['output_root'])
            self.assertEqual(adopted['manifest'], pilot['manifest'])
            self.assertEqual(adopted['record_namespace'], manifest['record_identity']['namespace'])
            self.assertEqual(adopted['adopted_from_family'], 'row-06-gzip-private-unresolved')
            self.assertEqual(adopted['packaging'], 'private_review_pending')
            self.assertEqual(journal.get('row-06-gzip-private-unresolved', table['table_id'])['manifest'], pilot['manifest'])
        finally:
            journal.close()
        self.assertFalse((self.work / 'row-06-gzip-batch').exists())
        mapping = json.loads((self.work / 'conversion-source-map.json').read_text())['tables']
        self.assertEqual(len(mapping), 1)
        self.assertEqual(mapping[0]['output_root'], pilot['output_root'])

    def test_ready_recovery_reads_only_the_interrupted_receipt(self):
        self.add_table(3)
        interrupted, _ = self.add_table(4)
        self.run_dispatch()
        journal = BatchJournal(self.work)
        try:
            journal.record('row-04-csv', interrupted['table_id'], 'interrupted',
                           message='Synthetic interruption after registry commit, before journal finalization')
        finally:
            journal.close()
        with mock.patch.object(data, '_load_ready', wraps=data._load_ready) as recovery:
            resumed = self.run_dispatch()
        self.assertEqual(recovery.call_count, 1)
        self.assertEqual(resumed['invocation']['recovered_tables'], 1)
        self.assertEqual(resumed['parallel']['workers_spawned'], 0)

    def test_unmounted_overflow_is_not_used_as_production_space(self):
        mount = self.work / PRIVATE_OUTPUT_MOUNT
        self.assertIsNone(private_output_mount(self.work))
        mount.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'not mounted'):
            self.run_dispatch()
        with self.assertRaisesRegex(ValueError, 'not mounted'):
            sources.build_source_document_map(self.work)
        self.assertFalse((self.work / 'parallel_batches.sqlite3').exists())
        mount.rmdir()
        mount.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'not mounted'):
            private_output_mount(self.work)

    @unittest.skipUnless(os.environ.get('SUBSTANCENET_TEST_BIND_SOURCE'),
                         'requires an isolated mount namespace and a separate filesystem')
    def test_bind_mount_keeps_receipts_and_source_lookup_across_restart(self):
        family = 'row-03-csv'
        original, _ = self.add_table(3)
        self.run_dispatch()
        with open_journal(self.work) as journal:
            accepted = journal.get(family, original['table_id'])
        self.assertEqual(accepted['output_root'], family + '-batch')
        manifest_path = self.work / accepted['output_root'] / accepted['manifest']
        accepted_manifest = manifest_path.read_bytes()
        new, asset = self.add_table(3, rows=11)
        mount = self.work / PRIVATE_OUTPUT_MOUNT
        mount.mkdir(parents=True)

        def tight_work(path, pids):
            return dict(ample_resources(path, pids), disk_free_bytes=2 * GIB + MIB)

        with tempfile.TemporaryDirectory(dir=os.environ['SUBSTANCENET_TEST_BIND_SOURCE']) as backing:
            self.assertNotEqual(Path(backing).stat().st_dev, self.work.stat().st_dev)
            subprocess.run(['sudo', '-n', 'mount', '--bind', backing, str(mount)], check=True)
            try:
                self.assertEqual(private_output_mount(self.work), mount)
                # A chunk with an uncached input that exceeds the work budget
                # cannot be admitted even when its output budget fits.
                plan = dispatch.plan_table_chunks

                def uncached_plan(*args, **kwargs):
                    for chunk in plan(*args, **kwargs):
                        yield dict(chunk, input_bytes=2 * MIB)

                with mock.patch.object(dispatch, 'plan_table_chunks', uncached_plan):
                    held = self.run_dispatch(resource_sampler=tight_work)
                self.assertEqual(held['invocation']['held_tables'], 1)
                self.assertEqual(held['parallel']['workers_spawned'], 0)
                # Work/input headroom cannot substitute for a full output volume.
                disk_usage = shutil.disk_usage

                def full_output(path):
                    usage = disk_usage(path)
                    return usage._replace(free=2 * GIB) if path == mount else usage

                with mock.patch.object(shutil, 'disk_usage', full_output):
                    held = self.run_dispatch()
                self.assertEqual(held['invocation']['held_tables'], 1)
                self.assertEqual(held['parallel']['workers_spawned'], 0)
                # Same table with cached input fits the separate output budget.
                run = self.run_dispatch(resource_sampler=tight_work)
                self.assertEqual(run['invocation']['validated_tables'], 1)
                with open_journal(self.work) as journal:
                    receipt = journal.get(family, new['table_id'])
                    self.assertEqual(journal.get(family, original['table_id']), accepted)
                    self.assertEqual(receipt['output_root'], str(PRIVATE_OUTPUT_MOUNT / (family + '-batch')))
                    self.assertEqual(receipt['packaging'], 'private_review_pending')
                    journal.record(family, new['table_id'], 'interrupted', message='fixture recovery')
                alternate_manifest = mount / (family + '-batch') / receipt['manifest']
                self.assertEqual(alternate_manifest.stat().st_dev, Path(backing).stat().st_dev)
                self.assertTrue((Path(backing) / alternate_manifest.relative_to(mount)).samefile(alternate_manifest))
                with mock.patch.object(data, '_load_ready', wraps=data._load_ready) as recovery:
                    resumed = self.run_dispatch(resource_sampler=tight_work)
                self.assertEqual(recovery.call_count, 1)
                self.assertEqual(resumed['invocation']['recovered_tables'], 1)
                self.assertEqual(resumed['parallel']['workers_spawned'], 0)
                self.assertEqual(manifest_path.read_bytes(), accepted_manifest)
                reconcile(self.work)
                inventory = [json.loads(line) for line in (self.work / 'output-reconciliation.jsonl').read_text().splitlines()]
                self.assertEqual({row['table_id']: row['output_root'] for row in inventory if row['state'] == 'candidate'},
                                 {original['table_id']: accepted['output_root'], new['table_id']: receipt['output_root']})
                result = sources.build_source_document_map(self.work)
                self.assertEqual(result['counts']['tables'], 2)
                self.assertEqual(result['counts']['unresolved_tables'], 0)
                interface = sources.MasterSourceInterface(self.work / result['manifest'])
                record = next(interface.scan(new['table_id'])).to_pylist()[0]
                self.assertEqual(record['code'], '0000000')
                trace = interface.trace(record[data.RECORD_ID_COLUMN], new['table_id'] + '-code')
                self.assertEqual(trace['source_document']['source_occurrence_id'], asset['asset_id'])
                # The first read can create an empty SQLite WAL, requiring one
                # signature refresh before this fixture has a stable cache hit.
                sources.build_source_document_map(self.work)
                self.assertEqual(sources.build_source_document_map(self.work)['cache_state'], 'unchanged')
            finally:
                subprocess.run(['sudo', '-n', 'umount', str(mount)], check=True)
            with self.assertRaisesRegex(ValueError, 'not mounted'):
                self.run_dispatch()
            with self.assertRaisesRegex(ValueError, 'not mounted'):
                sources.build_source_document_map(self.work)

    def test_lost_supervisor_stops_admission_without_changing_owner_controls(self):
        controls_path = self.work / 'parallel_controls.json'
        controls_path.write_text(json.dumps(dict(action='run', requested_workers=8, max_workers=8)))
        original = controls_path.read_bytes()
        start = Path('/proc/self/stat').read_text().rsplit(')', 1)[1].split()[19]
        with mock.patch.dict(os.environ, {'SUBSTANCENET_MASTER_SUPERVISOR_PID': str(os.getpid()),
                                        'SUBSTANCENET_MASTER_SUPERVISOR_START': start}):
            controls = ParallelControls(self.work)
            self.assertEqual(controls.read()['action'], 'run')
            os.environ['SUBSTANCENET_MASTER_SUPERVISOR_START'] = 'not-this-process'
            self.assertEqual(controls.read()['action'], 'stop')
            self.add_table(3)
            result = self.run_dispatch()
            self.assertTrue(result['parallel']['stopped'])
            self.assertEqual(result['parallel']['workers_spawned'], 0)
        self.assertEqual(controls_path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
