"""Offline restores through the real resolver, cache index, lock and ACS planner."""
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import substancenet_master_batch as batch
import substancenet_master_catalog as catalog
from substancenet_master_acs_restore import split_receipt


def sha(data):
    return hashlib.sha256(data).hexdigest()


class SplitStreaming(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.directory = Path(root.name)
        self.objects = self.directory / 'alternate'
        env = patch.dict(os.environ, {'SUBSTANCENET_CACHE_OBJECTS': str(self.objects),
                                      'SUBSTANCENET_DEFERRED_TABLES': ''})
        env.start()
        self.addCleanup(env.stop)
        self.cache = catalog.VerifiedFileCache(self.directory / 'cache', minimum_free_bytes=0)
        self.addCleanup(self.cache.close)
        store = catalog.GitMetadataStore(self.directory, self.cache)
        self.resolver = catalog.ExactArtifactResolver(store, None, allow_network=True)
        self.addCleanup(self.resolver.close)
        self.parts = [b'A' * 6000, b'B' * 6000, b'C' * 4000]
        self.data = b''.join(self.parts)
        self.receipt = split_receipt(dict(sha256=sha(self.data), bytes=len(self.data), ordered_members=[
            dict(file_bytes=len(data), sha256=sha(data), release_asset_id=index)
            for index, data in enumerate(self.parts, 1)]))
        self.calls = []
        self.resolver._http = self.fetch

    def fetch(self, url, headers):
        index = int(url.rsplit('/', 1)[1])
        self.calls.append(index)
        return io.BytesIO(self.parts[index - 1])

    def test_shared_restore_keeps_only_whole_object(self):
        with patch.object(catalog, 'CHUNK_BYTES', 513):
            result = self.resolver.restore(self.receipt)
        self.assertEqual(result.read_bytes(), self.data)
        self.assertEqual(list(self.objects.iterdir()), [result])
        self.assertEqual(self.cache.database.execute('SELECT COUNT(*) FROM cache').fetchone()[0], 1)
        self.assertEqual(self.cache.verification(result)['sha256'], sha(self.data))
        self.resolver.allow_network = False
        self.assertEqual(self.resolver.restore(self.receipt), result)
        self.assertEqual(self.calls, [1, 2, 3])

    def test_two_workers_share_one_restore_without_publishing_partial_bytes(self):
        ready = Barrier(2, timeout=5)
        def worker():
            cache = catalog.VerifiedFileCache(self.cache.directory, minimum_free_bytes=0)
            resolver = catalog.ExactArtifactResolver(catalog.GitMetadataStore(self.directory, cache),
                                                     None, allow_network=True)
            resolver._http = self.fetch
            try:
                ready.wait()
                return resolver.restore(self.receipt).read_bytes()
            finally:
                resolver.close()
                cache.close()
        with ThreadPoolExecutor(2) as pool:
            futures = [pool.submit(worker) for _ in range(2)]
            self.assertEqual([f.result(timeout=10) for f in futures], [self.data, self.data])
        self.assertEqual(self.calls, [1, 2, 3])

    def test_nested_single_part_does_not_open_parent_staging_twice(self):
        nested = dict(self.receipt['destination'], sha256=sha(self.data), size_bytes=len(self.data))
        self.receipt['destination'] = {'kind': 'github_split', 'parts': [nested]}
        self.assertEqual(self.resolver.restore(self.receipt).read_bytes(), self.data)
        self.assertEqual(self.calls, [1, 2, 3])

    def test_local_parts_are_reused_offline_and_untouched(self):
        before = {}
        for index, data in enumerate(self.parts):
            path = self.cache.ingest('saved-' + str(index), lambda: io.BytesIO(data),
                                     expected_sha256=sha(data), expected_size=len(data))
            before[path] = catalog.stat_identity(path)
        self.resolver.allow_network = False
        self.assertEqual(self.resolver.restore(self.receipt).read_bytes(), self.data)
        self.assertEqual(self.calls, [])
        self.assertEqual(before, {p: catalog.stat_identity(p) for p in before})

    def test_no_implicit_download_or_unsafe_stage(self):
        self.resolver.allow_network = False
        with self.assertRaises(catalog.SourceReferenceError):
            self.resolver.restore(self.receipt)
        self.assertEqual(self.calls, [])
        self.resolver.allow_network = True
        original = self.directory / 'original'
        original.write_bytes(b'retain')
        stage = self.objects / ('.restore-split-' + sha(self.data))
        for link in (stage.symlink_to, stage.hardlink_to):
            link(original)
            with self.assertRaises((OSError, catalog.SourceReferenceError)):
                self.resolver.restore(self.receipt)
            self.assertEqual(original.read_bytes(), b'retain')
            self.assertTrue(stage.exists())
            stage.unlink()

    def test_part_digest_and_boundaries_apply_even_when_whole_digest_matches(self):
        first, second, _ = self.receipt['destination']['parts']
        expected = first['sha256']
        first['sha256'] = sha(b'wrong')
        with self.assertRaises(catalog.DigestMismatch):
            self.resolver.restore(self.receipt)
        first['sha256'] = expected
        first['size_bytes'] -= 1
        second['size_bytes'] += 1
        with self.assertRaises(catalog.DigestMismatch):
            self.resolver.restore(self.receipt)
        self.assertIsNone(self.cache.lookup('artifact:' + sha(self.data)))
        self.assertEqual(list(self.objects.iterdir()), [])

    def test_wrong_order_cannot_commit(self):
        self.receipt['destination']['parts'].reverse()
        with self.assertRaises(catalog.DigestMismatch):
            self.resolver.restore(self.receipt)
        self.assertIsNone(self.cache.lookup('artifact:' + sha(self.data)))
        self.assertEqual(list(self.objects.iterdir()), [])

    def test_interruption_keeps_only_verified_prefix_and_resumes_at_part(self):
        def interrupt(url, headers):
            if url.endswith('/2'):
                raise catalog.SourceReferenceError('interrupted transfer')
            return self.fetch(url, headers)
        self.resolver._http = interrupt
        with self.assertRaisesRegex(catalog.SourceReferenceError, 'interrupted transfer'):
            self.resolver.restore(self.receipt)
        self.assertIsNone(self.cache.lookup('artifact:' + sha(self.data)))
        stage, = self.objects.iterdir()
        self.assertEqual(stage.read_bytes(), self.parts[0])
        with stage.open('ab') as stream:
            stream.write(b'incomplete tail')
        self.resolver._http = self.fetch
        result = self.resolver.restore(self.receipt)
        self.assertEqual(self.calls, [1, 2, 3])
        self.assertEqual(result.read_bytes(), self.data)
        self.assertEqual(list(self.objects.iterdir()), [result])

    def test_corrupted_prefix_is_rejected_instead_of_adopted(self):
        self.objects.mkdir()
        stage = self.objects / ('.restore-split-' + sha(self.data))
        stage.write_bytes(b'X' * len(self.parts[0]))
        with self.assertRaises(catalog.DigestMismatch):
            self.resolver.restore(self.receipt)
        self.assertIsNone(self.cache.lookup('artifact:' + sha(self.data)))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.resolver.restore(self.receipt).read_bytes(), self.data)

    def test_frozen_git_parts_and_single_part(self):
        for item in self.receipt['destination']['parts']:
            item.update(kind='git', path=str(item['asset_id']), commit='1' * 40)
        self.resolver.allow_network = False
        self.resolver.store.git_stream = lambda revision, name, blob: io.BytesIO(self.parts[int(name) - 1])
        self.assertEqual(self.resolver.restore(self.receipt).read_bytes(), self.data)
        self.assertEqual(len(list(self.objects.iterdir())), 1)
        self.receipt['destination']['parts'] = self.receipt['destination']['parts'][:1]
        self.receipt.update(size_bytes=len(self.parts[0]), sha256=sha(self.parts[0]))
        self.assertEqual(self.resolver.restore(self.receipt).read_bytes(), self.parts[0])
        self.assertEqual(self.calls, [])

    def test_admission_tracks_single_full_archive_and_per_table_output(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE TABLE records(catalog,identity,source_row,asset_id,ordinal,payload)')
        db.execute("INSERT INTO records VALUES('assets','asset',47,'asset',0,'{}')")
        family = batch.acs_sequence.FAMILY
        for n in [1, 2]:
            table = dict(asset_id='asset', table_id=str(n), row=47, format='zip', schema_complete=True,
                         name='retained-reader/sequence-%04d/e' % n,
                         schema_binding='Release-specific native reader dictionary',
                         evidence=[batch.acs_sequence.dictionary(2018)])
            db.execute("INSERT INTO records VALUES('tables',?,47,'asset',?,?)", (str(n), n, json.dumps(table)))
        config = dict(source_row=47, family=family, workbook_only=False)
        def plan():
            with patch.dict(batch.acs_sequence.ARCHIVES, {'asset': (2018, 'zip', sha(self.data), len(self.data))}):
                return next(batch.plan_table_chunks(db, self.cache, SimpleNamespace(get=lambda *x: None),
                                                    family, config, chunk_tables=2))
        fresh = plan()
        self.assertEqual((fresh['input_identity'], fresh['input_bytes']), (sha(self.data), len(self.data)))
        self.assertEqual(fresh['disk_bytes'], 2 * 384 * batch.MIB)
        self.cache.minimum_free_bytes = 100
        with patch.object(catalog.shutil, 'disk_usage', return_value=SimpleNamespace(free=len(self.data) + 99)):
            with self.assertRaisesRegex(catalog.SourceReferenceError, 'insufficient free'):
                self.resolver.restore(self.receipt)
        self.assertEqual(self.calls, [])
        self.assertEqual(plan(), fresh)
        self.resolver.restore(self.receipt)
        self.assertEqual(plan(), {**fresh, 'input_bytes': 0})
