"""Offline first-use concurrency and exact retry checks for native archive JSON."""
from contextlib import closing
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tarfile
from unittest import TestCase
from unittest.mock import patch

import substancenet_master_coverage as coverage
import substancenet_master_data as data
import substancenet_master_dispatch as dispatch
import test_master_dispatch as fixtures
from substancenet_master_catalog import canonical


class RegistryStartup(TestCase):
    family = 'row-34-native-archive-json'

    def setUp(self):
        fixture = self.fixture = fixtures.CensusDispatchTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        for key in ('SUBSTANCENET_DEFERRED_TABLES','SUBSTANCENET_CACHE_OBJECTS',
                    'SUBSTANCENET_RELEASE_TOKEN','OPENAI_API_KEY'):
            os.environ.pop(key, None)
        self.root = fixture.work / (self.family + '-batch')

    def add_archive(self, count):
        fixture = self.fixture
        stream = io.BytesIO()
        with tarfile.open(mode='w', fileobj=stream) as archive:
            for i in range(count):
                raw = json.dumps([{'id'+str(i): '005'}]).encode()
                member = tarfile.TarInfo(f'member-{i}.json')
                member.size = len(raw)
                archive.addfile(member, io.BytesIO(raw))
        payload = stream.getvalue()
        digest = hashlib.sha256(payload).hexdigest()
        fixture.cache.ingest('artifact:' + digest, lambda: io.BytesIO(payload),
                             expected_sha256=digest, expected_size=len(payload))
        source = 'snapshots/first-2025-12/row_34/files.tar'
        receipt = dict(receipt_id='local-archive', path=source, sha256=digest,
                       size_bytes=len(payload), destination=dict(kind='git',commit='1'*40,path='files.tar'))
        with fixture.restoration.database as db:
            db.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?)',
                       (receipt['receipt_id'], source, digest, len(payload), 1, canonical(receipt)))
        asset = dict(asset_id='archive', row=34, evidence_reference=source, path='files.tar',
                     sha256=digest, size_bytes=len(payload), format='tar', acquired=True,
                     registered=True, role='original', logical_original=True)
        ids = []
        with fixture.catalog as db:
            db.execute("INSERT INTO records VALUES('assets',1,'archive',34,'archive',NULL,NULL,?)",
                       (json.dumps(asset),))
            for i in range(count):
                task = f'row-34-table-{i:024x}'
                ids.append(task)
                member = f'member-{i}.json'
                table = dict(table_id=task, row=34, asset_id='archive', schema_id=f'schema-{i}',
                             name=member+'#records', format='tar', schema_complete=True,
                             sampling=dict(encoding='utf-8'), archive_member=member, json_container='records')
                schema = dict(schema_id=table['schema_id'],fields=[dict(
                    field_id=task+'-id',name='id'+str(i),position=0)])
                for kind, key, record in [('tables',task,table),('schemas',table['schema_id'],schema)]:
                    db.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?,?)',
                               (kind, i, key, 34, 'archive', task, table['schema_id'], json.dumps(record)))
        return ids

    def assert_visible(self):
        registry = self.root / data.REGISTRY_FILENAME
        self.assertTrue(registry.is_file(), 'Worker received a job before registry initialization')
        with closing(sqlite3.connect(registry.as_uri()+'?mode=ro',uri=True)) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM materializations').fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT value FROM coordinator_state WHERE key='manifest_bootstrapped'").fetchone()[0],'1')

    def test_two_concurrent_pilots_see_a_complete_registry(self):
        ids = self.add_archive(2)
        self.assertEqual(coverage.collect_file_coverage(self.fixture.work, force=True)['state'],'measured')
        self.assertFalse(self.root.exists())
        pool = dispatch.run_process_pool
        seen = []

        def watch(stream, **kwargs):
            def checked():
                for chunk in stream:
                    # The real pool buffers both chunks before starting either worker.
                    self.assert_visible()
                    seen.append(chunk['jobs'][0]['task_id'])
                    yield chunk
            return pool(checked(), **kwargs)

        with patch.object(dispatch, 'run_process_pool', watch):
            result = self.fixture.run_dispatch(drain=True)
        self.assertCountEqual(seen, ids)
        self.assertEqual(result['parallel']['peak_active_workers'], 2)
        self.assertEqual(result['invocation']['quality']['pilots'], 2)
        self.assertEqual(result['invocation']['validated_tables'], 2)
        self.assertEqual(result['invocation']['failed_tables'], 0)

    def test_scoped_retry_from_incomplete_registry(self):
        ids = self.add_archive(4)
        self.root.mkdir()
        # An interrupted coordinator created the file but no materializations table.
        with closing(sqlite3.connect(self.root/data.REGISTRY_FILENAME)) as db:
            db.execute('CREATE TABLE retained(value TEXT)')
            db.execute("INSERT INTO retained VALUES('keep')")
            db.commit()
        for task in ids[:3]:
            self.fixture.seed(self.family, task, 'failed', 'OperationalError: no such table: materializations')
        result = self.fixture.run_dispatch(table_ids=ids[:2],retry_failed=True)
        self.assertEqual(result['invocation']['validated_tables'],2)
        self.assertEqual(result['invocation']['failed_tables'],0)
        with fixtures.open_journal(self.fixture.work) as journal:
            self.assertEqual([journal.get(self.family,t)['state'] for t in ids[:3]],
                             ['validated','validated','failed'])
            self.assertIsNone(journal.get(self.family,ids[3]))
        with closing(sqlite3.connect(self.root/data.REGISTRY_FILENAME)) as db:
            self.assertEqual(db.execute('SELECT * FROM retained').fetchall(), [('keep',)])
        result = self.fixture.run_dispatch(table_ids=ids[:2],retry_failed=True)
        self.assertEqual(result['parallel']['workers_spawned'],0)
