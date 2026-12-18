"""Exercise the report checkout and retained edits against a local Git remote."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

import fcc_reporting
import reconcile_reporting as rr
import test_reconcile_reporting as base


class FCCReporting(unittest.TestCase):
    setUp = base.ReportSync.setUp
    tearDown = base.ReportSync.tearDown
    git = base.ReportSync.git
    files = base.ReportSync.files
    prepare = base.ReportSync.prepare
    configure = base.ReportSync.configure

    def test_local_history_and_overlapping_mirror(self):
        (self.repo/'STATUS.md').write_text('pilot report')
        self.git('commit','-qm','pilot report','--','STATUS.md')
        before = self.git('rev-parse','HEAD')
        self.assertTrue(fcc_reporting.sync(self.home))
        self.assertEqual(self.git('rev-parse','HEAD^1'),before)
        self.assertEqual(self.git('rev-parse','HEAD^2'),self.remote)
        self.assertEqual((self.repo/'STATUS.md').read_text(),'pilot report')
        self.assertFalse(self.git('diff','--name-only','HEAD',self.remote,'--','runtime'))
        self.assertFalse(self.git('diff','--cached','--name-only'))
        self.assertEqual(self.files()[rr.MIRRORS[0]], self.saved[rr.MIRRORS[0]])
        self.assertIn(b'a = 1',self.files()[rr.MIRRORS[1]])
        self.assertIn(b'b = 3',self.files()[rr.MIRRORS[1]])
        backup, = self.home.glob('substancenet-report-backup-*')
        self.assertEqual({n:(backup/'local'/n).read_bytes() for n in self.saved},self.saved)
        self.assertEqual(backup.stat().st_mode & 0o777,0o700)
        status = self.git('status','--porcelain')
        self.assertTrue(fcc_reporting.sync(self.home))
        self.assertEqual(status,self.git('status','--porcelain'))

    def test_staged_changes_retained(self):
        self.git('add','other')
        self.assertFalse(fcc_reporting.sync(self.home))
        self.assertEqual(self.git('diff','--cached','--name-only'),'other')
        self.assertEqual(self.files(),self.saved)

    def test_git_failure_keeps_all_local_changes(self):
        self.git('remote','set-url','origin',str(self.home/'missing'))
        self.assertFalse(fcc_reporting.sync(self.home))
        self.assertEqual(self.files(),self.saved)
        self.assertEqual(self.git('rev-parse','HEAD'),self.original)

    def test_no_credentials_in_failure_output(self):
        stream = io.StringIO()
        with redirect_stdout(stream), patch.object(fcc_reporting,'reconcile',
                side_effect=subprocess.TimeoutExpired(['git','secret'],1)):
            self.assertFalse(fcc_reporting.sync(self.home))
        self.assertNotIn('secret',stream.getvalue())


if __name__ == '__main__':
    unittest.main()
