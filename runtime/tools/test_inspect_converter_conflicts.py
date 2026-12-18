"""Offline conflict report tests using synthetic home directories."""
from hashlib import sha256
import json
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
    def run_probe(self,code=0,full=False):
        before=self.snapshot()
        result=subprocess.run([sys.executable,'-IB','-']+(['--full'] if full else []),input=self.script,text=True,
                     capture_output=True,env={'HOME':str(self.home)},cwd=self.home,timeout=15)
        self.assertEqual(result.returncode,code,result.stderr[:160])
        self.assertEqual(before,self.snapshot())
        return result.stdout
    def full(self):
        report=self.run_probe(full=True)
        self.assertTrue(report.isascii())
        rows=report.splitlines()
        self.assertEqual(rows[0],'BEGIN SUBSTANCENET CONVERTER REPORT')
        self.assertEqual(rows[-1],'END SUBSTANCENET CONVERTER REPORT')
        self.assertNotIn('Withheld for length',report)
        parsed=json.loads('\n'.join(rows[1:-1]))
        self.assertEqual(parsed['archive_sha256'],probe.ARCHIVE_DIGEST)
        self.assertEqual([m['module'] for m in parsed['modules']],list(probe.MODULES))
        return parsed['modules']
    def check_round_trip(self):
        with ZipFile(self.archive) as z:
            for m in self.full():
                p=self.repo/('substancenet_master_'+m['module']+'.py')
                original=z.read(m['base']+'/runtime/SubstanceNet/'+p.name)
                self.assertEqual(sha256(original).hexdigest(),m['base_sha256'])
                self.assertEqual(m['withheld_line_numbers'],[])
                rows=probe.lines(original)
                for edit in reversed(m['edits']):
                    rows[edit['start']:edit['stop']]=edit['replacement']
                for i in m['crlf_indexes']:
                    rows[i]=rows[i].replace('\n','\r\n')
                actual=''.join(rows).encode('utf-8-sig' if m['utf8_bom'] else 'utf-8')
                self.assertEqual(actual,p.read_bytes())
                self.assertEqual(sha256(actual).hexdigest(),m['live_sha256'])
    def test_full_large_patch(self):
        self.files('root-base')
        p=self.repo/'substancenet_master_dispatch.py'
        rows=p.read_text().splitlines(keepends=True)
        del rows[60:62]
        for i in reversed(range(0,160,4)):
            rows.insert(i,'# local %d\n'%i)
        rows+=['# '+('extended edit ' * 60)+'\r\n']*100
        rows+=['# non-ASCII \u03c0, no final newline']
        p.write_bytes(''.join(rows).encode('utf-8-sig'))
        self.check_round_trip()
    def test_full_release_changes(self):
        with ZipFile(self.archive) as z:
            for name in probe.MODULES:
                p=self.repo/('substancenet_master_'+name+'.py')
                p.write_bytes(z.read('runtime/SubstanceNet/'+p.name))
        self.check_round_trip()
    def test_full_withheld(self):
        self.files()
        p=self.repo/'substancenet_master_data.py'
        with p.open('a') as f:
            f.write("\npassword='hidden-value'\nurl='https://example.org?sig=hidden-value'\n")
            f.write("token='hidden-value'\nunknown='"+'b'*64+"'\n")
            f.write("_LOCAL_SIGNATURE_PAIRS = {'csv': ('"+'c'*64+"',)}\n")
        m=self.full()[2]
        self.assertEqual(len(m['withheld_line_numbers']),4)
        self.assertNotIn('hidden-value',str(m))
        self.assertNotIn('b'*64,str(m))
        self.assertIn('c'*64,str(m))
        self.assertEqual(sum(e['replacement'].count(None) for e in m['edits']),4)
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
        self.run_probe(1,full=True)
    def test_link_rejected(self):
        self.files()
        p=self.repo/'substancenet_master_batch.py'
        p.unlink()
        p.symlink_to(self.prior)
        self.run_probe(1)
        self.run_probe(1,full=True)

if __name__=='__main__':unittest.main()
