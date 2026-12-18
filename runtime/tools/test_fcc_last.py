"""Offline tests for the one-archive FCC runner. No production files or network."""
from contextlib import closing
import hashlib
import io
import os
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import run_fcc_last as last
import test_fcc_remaining as helpers

B = last.LAST


class LastArchive(unittest.TestCase):
    def setUp(self):
        fixture = self.fixture = helpers.Groups()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        self.home, self.work = fixture.home, fixture.work
        fixture.free = 3_800_000_000
        fixture.data = 2_242_580_480
        for item in last.batch.BUNDLES:
            if item not in (B,last.batch.PILOT):
                fixture.record(item)
        fixture.launch.side_effect = self.command
        self.report = fixture.stack.enter_context(patch.object(last,'report'))
        self.stage = fixture.stack.enter_context(patch.object(last,'stage',return_value=True))
        self.code = 0

    def command(self,args,cwd,check=False):
        f = self.fixture
        if args[1] == 'stop':
            return f.controller(args,cwd,check)
        self.assertEqual(cwd,self.home)
        self.assertEqual(args,[str(self.home/'SubstanceNet/substancenet'),'convert','--workers','1',
                               '--target-free-gib','0','--source-row','50','--table-id',B.pages_id])
        if f.mode == 'stop':
            return SimpleNamespace(returncode=130)
        f.marker.unlink()
        if f.mode != 'defer':
            f.record(B,'failed' if f.mode=='failure' else 'validated')
        return SimpleNamespace(returncode=self.code)

    def run_job(self):
        return last.run(self.home,{},True)

    def test_only_missing_and_noop_when_done(self):
        self.assertEqual(self.run_job(),0)
        self.fixture.finish.assert_called_once_with(self.home,self.work,B)
        self.assertTrue(self.fixture.marker.exists())
        self.assertEqual(self.run_job(),0)
        self.assertEqual(self.fixture.launch.call_count,2)
        self.stage.assert_called_once()

    def test_preview(self):
        self.assertEqual(last.run(self.home,{},False),0)
        self.stage.assert_not_called()
        self.fixture.launch.assert_not_called()

    def test_another_archive(self):
        with closing(sqlite3.connect(self.fixture.journal)) as db, db:
            db.execute("DELETE FROM jobs WHERE task_id=?",(last.batch.BUNDLES[0].pages_id,))
        with self.assertRaisesRegex(ValueError,'Expected only'):
            self.run_job()
        self.stage.assert_not_called()
        self.fixture.launch.assert_not_called()

    def test_deferred_even_on_zero_exit(self):
        self.fixture.mode = 'defer'
        self.assertEqual(self.run_job(),3)
        self.fixture.finish.assert_not_called()
        self.assertTrue(self.fixture.marker.exists())

    def test_failed_job(self):
        self.fixture.mode = 'failure'
        with self.assertRaisesRegex(ValueError,'No retry'):
            self.run_job()
        self.fixture.finish.assert_not_called()

    def test_owner_stop(self):
        self.fixture.mode = 'stop'
        with self.assertRaisesRegex(RuntimeError,'Stop or pause'):
            self.run_job()
        self.fixture.finish.assert_not_called()

    def test_owner_change(self):
        def change(*args):
            self.fixture.marker.write_text('{"action":"stop"}')
            return True
        self.stage.side_effect = change
        with self.assertRaisesRegex(RuntimeError,'controls'):
            self.run_job()
        self.fixture.launch.assert_not_called()

    def test_staging_deferred(self):
        self.stage.side_effect = last.InsufficientSpace('data volume')
        self.assertEqual(self.run_job(),3)
        self.fixture.launch.assert_not_called()

    def test_low_after_restore(self):
        self.fixture.free = 3_444_461_604
        self.assertEqual(self.run_job(),3)
        self.fixture.launch.assert_not_called()

    def test_cache_hit_kept(self):
        self.stage.return_value = False
        self.assertEqual(self.run_job(),0)
        self.fixture.finish.assert_not_called()

    def test_separate_disk_bounds(self):
        reserve = 512*last.MIB
        check = lambda: last.fits(self.home,self.work,B,reserve,False)
        self.assertLess(last.batch.capacity(self.home,self.work),last.batch.cost(B))
        self.assertTrue(check())
        self.fixture.free = 3_444_461_605
        self.fixture.data = 2_021_539_840
        self.assertTrue(check())
        self.fixture.data -= 1
        self.assertFalse(check())
        self.assertTrue(last.fits(self.home,self.work,B,reserve,True))
        self.fixture.data += 1
        self.fixture.free -= 1
        self.assertFalse(check())
        (self.work/'parallel_controls.json').write_text('{"disk_reserve_bytes":1073741824}')
        self.assertEqual(last.disk_reserve(self.work),1024*last.MIB)


class Restore(unittest.TestCase):
    def setUp(self):
        f = self.f = helpers.Groups()
        self.addCleanup(f.doCleanups)
        f.setUp()
        f.work = f.home/"data/parquet-master"/last.batch.TASK
        self.root = f.work/'inputs/cache/objects'
        self.root.mkdir(parents=True)
        self.directory = self.root.parent
        with closing(last.VerifiedFileCache(self.directory)):
            pass
        self.source = b'fixture bytes'
        self.b = B._replace(archive_size=len(self.source),archive_sha256=hashlib.sha256(self.source).hexdigest())
        self.path = self.root/self.b.archive_sha256
        f.stack.enter_context(patch.object(last.fcc_batch_cache,'_catalog'))
        f.stack.enter_context(patch.dict(os.environ,{'SUBSTANCENET_CACHE_OBJECTS':str(f.home/'alternate')}))
        self.transfer = f.stack.enter_context(patch.object(last.ExactArtifactResolver,'_http',
                                                        side_effect=lambda url,headers:io.BytesIO(self.source)))

    def stage(self):
        return last.stage(self.f.home,self.f.work,self.b,512*last.MIB,lambda:None)

    def test_ingest_reuse(self):
        self.assertTrue(self.stage())
        self.assertEqual(self.path.read_bytes(),self.source)
        self.assertEqual(os.environ['SUBSTANCENET_CACHE_OBJECTS'],str(self.f.home/'alternate'))
        self.assertFalse(self.stage())
        self.transfer.assert_called_once()
        self.assertEqual(self.transfer.call_args.args[0],
                         'https://api.github.com/repos/LukeJamesMiller/SubstanceNet/releases/assets/863912179')
        self.f.begin.assert_called_once()

    def test_wrong_digest(self):
        self.source = b'changed bytes'
        with self.assertRaisesRegex(RuntimeError,'SHA-256'):
            self.stage()
        self.assertEqual(list(self.root.iterdir()),[])
        self.assertEqual(os.environ['SUBSTANCENET_CACHE_OBJECTS'],str(self.f.home/'alternate'))

    def test_foreign_object(self):
        self.path.write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError,'appeared'):
            self.stage()
        self.assertEqual(self.path.read_bytes(),b'keep')
        self.transfer.assert_not_called()

    def test_too_little_data_space(self):
        self.f.data = 640*last.MIB
        with self.assertRaises(last.InsufficientSpace):
            self.stage()
        self.transfer.assert_not_called()
        self.f.begin.assert_not_called()


if __name__ == '__main__':
    unittest.main()
