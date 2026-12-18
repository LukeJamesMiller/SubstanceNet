"""Offline conflict report tests using synthetic home directories."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
import inspect_converter_conflicts as probe

HERE=Path(__file__).resolve().parent
PACKAGE=HERE.parent/probe.ARCHIVE
if not PACKAGE.exists():
    PACKAGE=HERE.parent/'release'/probe.ARCHIVE

class Reports(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home=Path(t.name)
        self.repo=self.home/'SubstanceNet'
        self.repo.mkdir()
        self.archive=self.home/'substancenet-install.test'/probe.ARCHIVE
        self.archive.parent.mkdir()
        self.archive.write_bytes(PACKAGE.read_bytes())
        self.prior=self.home/'substancenet-install.old'/probe.ARCHIVE
        self.prior.parent.mkdir()
        self.prior.write_bytes(b'wrong')
        self.script=(HERE/'inspect_converter_conflicts.py').read_text()
    def files(self,base='base'):
        with ZipFile(self.archive) as z:
            for name in probe.MODULES:
                p=self.repo/('substancenet_master_'+name+'.py')
                original=z.read(base+'/runtime/SubstanceNet/'+p.name)
                p.write_bytes(original.replace(b'import json\n',b'import json\n# local edit\n',1))
    def snapshot(self):
        return {p:(p.stat().st_mtime_ns,sha256(p.read_bytes()).hexdigest())
            for p in self.home.rglob('*') if p.is_file()}
    def run_probe(self,code=0):
        before=self.snapshot()
        result=subprocess.run([sys.executable,'-IB','-'],input=self.script,text=True,
                     capture_output=True,env={'HOME':str(self.home)},cwd=self.home,timeout=15)
        self.assertEqual(result.returncode,code,result.stderr[:160])
        self.assertEqual(before,self.snapshot())
        return result.stdout
    def test_both_sources(self):
        for base in ['base','root-base']:
            self.files(base)
            output=self.run_probe()
            self.assertEqual(output.count(' '+base+' hunks'),4)
            self.assertIn('+# local edit',output)
    def test_redaction(self):
        self.files()
        p=self.repo/'substancenet_master_coverage.py'
        p.write_bytes(p.read_bytes().replace(b'FROM jobs WHERE', b"password='hidden-value' FROM jobs WHERE",1))
        report=self.run_probe()
        self.assertNotIn('hidden-value',report)
        self.assertIn('withheld',report)
    def test_tampered_archives(self):
        self.files()
        self.archive.write_bytes(b'bad archive')
        self.run_probe(1)
    def test_link_rejected(self):
        self.files()
        p=self.repo/'substancenet_master_batch.py'
        p.unlink()
        p.symlink_to(self.prior)
        self.run_probe(1)

if __name__=='__main__':unittest.main()
