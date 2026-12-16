"""Offline owner controls and transport retirement using a real, disposable cache."""
from contextlib import redirect_stdout
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import substancenet_master_acs_sequence as sequence
from substancenet_master_catalog import VerifiedFileCache
from next_agent import storage, owner, retained
from next_agent.state import write, read


def digest(content):
    return hashlib.sha256(content).hexdigest()


class TransportRelease(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.primary = home / '.substancenet-runtime'
        self.state = self.primary / 'state'
        self.work = home / 'parquet-master/task'
        self.task = self.state / 'parquet-master/task'
        self.repo = home / 'repo'
        self.repo.mkdir()
        self.objects = storage.alternate_cache(self.work, self.primary)
        self.enterContext(patch.dict(os.environ, {'HOME':str(home),'SUBSTANCENET_CACHE_OBJECTS':str(self.objects),
                                                  'GIT_CONFIG_NOSYSTEM':'1','GIT_ALLOW_PROTOCOL':'file'}))
        self.cache = VerifiedFileCache(self.work / 'inputs/cache', minimum_free_bytes=0)
        self.addCleanup(self.cache.close)
        self.parts = [b'zip/a'*1300, b'zip/b'*1200]
        self.content = b''.join(self.parts)
        self.paths = [self.put(b) for b in self.parts]
        self.archive = self.put(self.content)
        self.enterContext(patch.object(sequence, 'ARCHIVES',
            {'fixture':(2017,'zip',digest(self.content),len(self.content))}))
        name = 'All_Geographies_Not_Tracts_Block_Groups.zip'
        path = self.repo / sequence.ROOT / 'native-originals/2017' / (name+'.sidecar.json')
        write(path, dict(year=2017, file_name=name, file_bytes=len(self.content),sha256=digest(self.content),
                  parts=[dict(sha256=digest(b),file_bytes=len(b),release_asset_id=i) for i,b in enumerate(self.parts,1)]))
        def git(*args):
            return subprocess.check_output(['git','-C',str(self.repo),*args],text=True).strip()
        git('init','-q')
        git('add','.')
        git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','Frozen route')
        revision = git('rev-parse','HEAD')
        self.enterContext(patch.object(retained,'FROZEN_REVISION',revision))
        # An edited worktree cannot supply release authorization.
        path.write_text('{}')
        self.latest = self.state/'parquet-master/latest.json'
        write(self.latest, dict(task_mode='parquet-master',budget_epoch=retained.EPOCH,task_key='task',
              input_revision=revision,task_directory=str(self.task),work_directory=str(self.work),run_id='existing'))
        self.stop = self.latest.parent/'stop.json'
        write(self.stop, {'action':'stop'})
        self.lock = self.task/'next-agent/controller.lock'
        self.lock.parent.mkdir(parents=True)
        self.lock.touch()

    def put(self, b):
        return self.cache.ingest('artifact:'+digest(b),lambda:io.BytesIO(b),expected_sha256=digest(b),
                                 expected_size=len(b))

    def cli(self,*args):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(owner.main(['--repo',str(self.repo),'--state-dir',str(self.state),'storage',*args]),0)
        return json.loads(out.getvalue())

    def test_owner_only_preview_exact_release_and_recovery(self):
        latest = self.latest.read_bytes()
        with patch.object(storage,'_verify_assembly',side_effect=AssertionError('payload verification in preview')):
            preview = self.cli()
        self.assertEqual(preview['candidate_parts'],2)
        self.assertEqual([c['part_sha256'] for c in preview['candidates']], [p.name for p in self.paths])
        self.assertEqual({c['volume'] for c in preview['candidates']}, {'primary'})
        self.assertTrue(all(p.is_file() for p in self.paths))
        with self.assertRaises(ValueError):
            self.cli('--release-transport','wrong')
        report = self.cli('--release-transport',preview['preview_sha256'])
        self.assertEqual(report['removed_parts'],2)
        self.assertEqual(report['released_allocated_bytes'],preview['candidate_allocated_bytes'])
        self.assertEqual(self.archive.read_bytes(),self.content)
        self.assertEqual(self.cache.lookup('artifact:'+digest(self.content)),self.archive)
        proof = read(report['receipt'])
        self.assertEqual(proof['removed'],[digest(b) for b in self.parts])
        for part, original in zip(proof['plan']['groups'][0]['route']['parts'],self.parts):
            self.assertIsNone(self.cache.lookup('artifact:'+part['sha256']))
            self.assertEqual(self.archive.read_bytes()[part['offset']:part['offset']+part['size']],original)
        self.assertEqual(self.cli()['candidate_parts'],0)
        self.assertEqual(latest,self.latest.read_bytes())
        self.assertTrue(self.stop.exists())

    def test_no_matching_archive_and_changed_scope(self):
        prior = self.cli()
        self.archive.write_bytes(b'X'*len(self.content))
        self.assertEqual(self.cli()['candidate_parts'],0)
        with self.assertRaises(ValueError):
            self.cli('--release-transport',prior['preview_sha256'])
        self.assertTrue(all(p.is_file() for p in self.paths))

    def test_no_new_permission_from_stale_or_forged_cache_receipt(self):
        self.archive.write_bytes(b'x'*len(self.content))
        self.cache._remember('artifact:'+digest(self.content),self.archive,digest(self.content),len(self.content))
        token=self.cli()['preview_sha256']
        with self.assertRaisesRegex(ValueError,'segment'):
            self.cli('--release-transport',token)
        self.assertTrue(all(p.is_file() for p in self.paths))

    def test_alias_hardlink_symlink_altered_identity_and_open_reader(self):
        with self.paths[0].open('rb'):
            self.assertEqual(self.cli()['candidate_parts'],1)
        os.link(self.paths[0],self.objects/'linked')
        self.cache._remember('other-key',self.paths[1],self.paths[1].name,len(self.parts[1]))
        self.assertEqual(self.cli()['candidate_parts'],0)
        self.paths[1].unlink()
        self.paths[1].symlink_to(self.paths[0])
        self.assertEqual(self.cli()['candidate_parts'],0)

    def test_registry_and_parquet_reference_exclusion(self):
        registry=self.work/'row-47-fixture-batch/provenance.sqlite'
        registry.parent.mkdir()
        with sqlite3.connect(registry) as db:
            db.executescript('CREATE TABLE materializations(input_path,stat_json); CREATE TABLE artifacts(sha256);')
            db.execute('INSERT INTO materializations VALUES(?,?)',(str(self.paths[0]),'{}'))
            db.execute('INSERT INTO artifacts VALUES(?)',(self.paths[1].name,))
        db.close()
        self.assertEqual(self.cli()['candidate_parts'],0)
        file=self.put(b'PAR1adopted')
        self.assertIsNone(storage._transport_object(self.cache.database,(self.objects,),file.name,
                                                   file.stat().st_size,part=True))

    def test_stopped_owner_required_and_busy_lock(self):
        with self.lock.open('rb') as handle:
            fcntl.flock(handle,fcntl.LOCK_EX)
            with self.assertRaises(BlockingIOError):
                self.cli()
        self.stop.unlink()
        with self.assertRaisesRegex(ValueError,'stop'):
            self.cli()
        self.assertTrue(all(p.is_file() for p in self.paths))

    def test_new_reader_during_verification_keeps_every_part(self):
        token = self.cli()['preview_sha256']
        original = storage._verify_assembly
        def verify(group, allowed):
            original(group, allowed)
            self.enterContext(self.paths[0].open('rb'))
        with patch.object(storage, '_verify_assembly', verify), self.assertRaisesRegex(ValueError, 'references'):
            self.cli('--release-transport', token)
        self.assertTrue(all(p.is_file() for p in self.paths))

    def test_owner_revokes_stop_after_proof_before_first_removal(self):
        token = self.cli()['preview_sha256']
        def revoke(path, proof):
            write(path, proof)
            self.stop.unlink()
        with patch.object(storage, 'write', revoke), self.assertRaisesRegex(ValueError, 'controls'):
            self.cli('--release-transport', token)
        self.assertTrue(all(p.is_file() for p in self.paths))
        self.assertEqual(self.archive.read_bytes(), self.content)
