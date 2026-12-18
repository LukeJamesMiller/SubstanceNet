import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import reconcile_reporting as rr


class ReportSync(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        upstream = self.home/'upstream'
        self.repo = upstream
        upstream.mkdir()
        self.git('init','-q','-b','main')
        self.configure()
        for name in rr.MIRRORS:
            path = upstream/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('a = 0\n' + '# shared\n'*15 + 'b = 0\n')
        (upstream/rr.CONTRACT).write_text('Original prompt\n')
        (upstream/'other').write_text('one')
        (upstream/'STATUS.md').write_text('initial report')
        (upstream/'substancenet_master_batch.py').write_text('engine\n')
        self.git('add','.')
        self.git('commit','-qm','baseline')
        self.git('clone','-q',str(upstream),str(self.home/'SubstanceNet'))
        for name in rr.MIRRORS:
            path = upstream/name
            path.write_text(path.read_text().replace('a = 0','a = 1'))
        (upstream/rr.CONTRACT).write_text('Updated prompt\n')
        self.git('commit','-qam','runtime')
        self.upstream = upstream
        self.remote = self.git('rev-parse','HEAD')
        self.repo = self.home/'SubstanceNet'
        self.configure()
        (self.repo/'other').write_text('old stashed changes')
        self.git('stash','push','-qm','existing')
        self.stash = self.git('rev-parse','refs/stash')
        (self.repo/'other').write_text('unrelated local edits')
        (self.repo/'substancenet_master_batch.py').write_text('live pending engine')
        (self.repo/'untracked').write_text('my file')
        (self.home/'ledger').write_text('private')
        self.original = self.git('rev-parse','HEAD')
        self.prepare()

    def configure(self):
        self.git('config','user.name','test')
        self.git('config','user.email','test@example.com')
        self.git('config','commit.gpgsign','false')

    def prepare(self):
        left, right, changed = [self.repo/p for p in rr.MIRRORS]
        left.write_text(left.read_text().replace('a = 0','a = 2'))
        right.write_text(right.read_text().replace('b = 0','b = 3'))
        changed.write_text((self.upstream/rr.MIRRORS[2]).read_text())
        (self.repo/rr.CONTRACT).write_text('Updated prompt\n')
        self.saved = self.files()

    def files(self):
        return {name:(self.repo/name).read_bytes() for name in (*rr.MIRRORS,rr.CONTRACT)}

    def git(self,*args):
        return subprocess.run(['git','-C',str(self.repo),*args],capture_output=True,check=True,text=True).stdout.strip()

    def tearDown(self):
        self.assertEqual((self.repo/'other').read_text(),'unrelated local edits')
        self.assertEqual((self.repo/'untracked').read_text(),'my file')
        self.assertEqual((self.repo/'substancenet_master_batch.py').read_text(),'live pending engine')
        self.assertEqual((self.home/'ledger').read_text(),'private')
        self.assertEqual(self.git('rev-parse','refs/stash'),self.stash)
        self.assertEqual(self.git('-C',str(self.upstream),'rev-parse','HEAD'),self.remote)

    def inspect(self):
        path = rr.reconcile(self.home)
        self.assertEqual({n:(path/'local'/n).read_bytes() for n in self.saved},self.saved)
        self.assertEqual(path.stat().st_mode & 0o777, 0o700)
        left, right, changed = [self.repo/p for p in rr.MIRRORS]
        self.assertTrue(left.read_text().startswith('a = 1'))
        self.assertTrue(right.read_text().startswith('a = 1'))
        self.assertTrue(right.read_text().endswith('b = 3\n'))
        self.assertEqual((self.repo/rr.CONTRACT).read_text(),'Updated prompt\n')
        self.assertEqual(changed.read_text(),(self.upstream/rr.MIRRORS[2]).read_text())
        self.assertFalse(self.git('diff','--cached','--name-only'))
        self.assertFalse(self.git('diff','--name-only',self.remote,'HEAD','--','runtime'))
        before = self.git('status','--porcelain')
        self.assertIsNone(rr.reconcile(self.home))
        self.assertEqual(before,self.git('status','--porcelain'))

    def test_fast_forward(self):
        self.inspect()
        self.assertEqual(self.git('rev-parse','HEAD'),self.remote)

    def test_report_divergence(self):
        (self.repo/'STATUS.md').write_text('new report')
        self.git('commit','-qm','report','--','STATUS.md')
        local = self.git('rev-parse','HEAD')
        self.inspect()
        self.assertEqual(self.git('rev-parse','HEAD^1'),local)
        self.assertEqual(self.git('rev-parse','HEAD^2'),self.remote)
        self.assertEqual((self.repo/'STATUS.md').read_text(),'new report')

    def test_staged_refusal(self):
        self.git('add','other')
        with self.assertRaisesRegex(ValueError,'staged'):
            rr.reconcile(self.home)
        self.assertEqual(self.files(),self.saved)
        self.assertEqual(self.git('diff','--cached','--name-only'),'other')

    def test_contract_conflict(self):
        (self.repo/rr.CONTRACT).write_text('only my local prompt')
        saved = self.files()
        with self.assertRaisesRegex(ValueError,'owner instructions'):
            rr.reconcile(self.home)
        self.assertEqual(self.files(),saved)

    def test_failed_merge_restores_changes(self):
        (self.repo/'STATUS.md').write_text('new report')
        self.git('commit','-qm','report','--','STATUS.md')
        local = self.git('rev-parse','HEAD')
        hook = self.repo/'.git/hooks/pre-merge-commit'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o700)
        with self.assertRaisesRegex(ValueError,'Git merge failed'):
            rr.reconcile(self.home)
        self.assertEqual(self.files(),self.saved)
        self.assertEqual(self.git('rev-parse','HEAD'),local)
        self.assertFalse((self.repo/'.git/MERGE_HEAD').exists())
        self.assertFalse(self.git('diff','--cached','--name-only'))

    def test_symlink(self):
        mirror = self.repo/rr.MIRRORS[0]
        mirror.unlink()
        mirror.symlink_to(self.home/'ledger')
        with self.assertRaisesRegex(ValueError,'linked'):
            rr.reconcile(self.home)

    def test_unrelated_incoming(self):
        (self.upstream/'other').write_text('new upstream work')
        self.git('-C',str(self.upstream),'commit','-qam','other work')
        self.remote = self.git('-C',str(self.upstream),'rev-parse','HEAD')
        with self.assertRaisesRegex(ValueError,'upstream changes'):
            rr.reconcile(self.home)
        self.assertEqual(self.files(),self.saved)
