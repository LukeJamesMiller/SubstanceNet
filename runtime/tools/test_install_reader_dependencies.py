from contextlib import redirect_stdout
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import install_reader_dependencies as setup


class ReaderSetup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.python = self.home / 'substancenet-parquet/bin/python'
        self.python.parent.mkdir(parents=True)
        self.python.touch()
        self.missing = dict.fromkeys(['FileGDB', 'openpyxl', 'pypdf', 'OpenFileGDB preview',
                                     'ESRI Shapefile preview'], False)
        self.ready = dict.fromkeys(self.missing, True)

    def fixture(self, before, after, *, prefix=None, fail_apt=False, **options):
        self.log = io.StringIO()
        with patch.object(setup, 'inspect_readers', side_effect=[(before,setup.SYSTEM),(after,setup.SYSTEM)]), \
                patch.object(setup, 'probe', return_value=prefix or str(self.python.parent.parent)), \
                patch.object(setup.os, 'geteuid', return_value=1000), \
                patch.object(setup.shutil, 'which', return_value='/bin/tool'), \
                patch.object(setup.subprocess, 'run') as run, redirect_stdout(self.log):
            if fail_apt:
                run.side_effect = subprocess.CalledProcessError(1, 'apt-get')
            self.result = setup.install_readers(self.home, **options)
            return [c.args[0] for c in run.call_args_list]

    def test_dry_run(self):
        self.assertEqual(self.fixture(self.missing,self.ready),[])
        self.assertFalse(self.result)
        self.assertIn('Administrator command:',self.log.getvalue())

    def test_skip_installed(self):
        self.assertEqual(self.fixture(self.ready,self.ready,apply=True,system_gdal=True),[])
        self.assertTrue(self.result)

    def test_missing_wheels_and_gdal(self):
        pip, apt = self.fixture(self.missing,self.ready,apply=True,system_gdal=True)
        self.assertEqual(pip[0],str(self.python))
        self.assertIn('--only-binary=:all:',pip)
        self.assertEqual(pip[-2:],list(setup.WHEELS.values()))
        self.assertEqual(apt[:3],['/usr/bin/sudo','--','/usr/bin/apt-get'])
        self.assertEqual(apt[-2:],['python3-gdal','gdal-bin'])
        self.assertTrue(self.result)

    def test_only_one_wheel_and_no_sudo(self):
        pip, = self.fixture(dict(self.missing,openpyxl=True),self.missing,apply=True)
        self.assertNotIn(setup.WHEELS['openpyxl'],pip)
        self.assertIn(setup.WHEELS['pypdf'],pip)
        self.assertFalse(self.result)

    def test_no_system_pip(self):
        with self.assertRaisesRegex(ValueError, 'virtual environment'):
            self.fixture(self.missing,self.ready,prefix='/usr',apply=True)

    def test_no_sudo_rights(self):
        before = dict(self.ready,FileGDB=False)
        apt, = self.fixture(before,before,apply=True,system_gdal=True,fail_apt=True)
        self.assertNotIn('gdal-bin',apt)
        self.assertIn('Run as an administrator:',self.log.getvalue())
        self.assertFalse(self.result)

    def test_osgeo_selection_matches_layer_worker(self):
        with patch.object(setup, 'probe',side_effect=[None,'OpenFileGDB ESRI Shapefile','','','']):
            result,python = setup.inspect_readers(self.python)
            self.assertEqual(python,setup.SYSTEM)
            self.assertEqual(result,self.ready)
        with patch.object(setup, 'probe',side_effect=['','OpenFileGDB',None,'','']):
            result,python = setup.inspect_readers(self.python)
            self.assertEqual(python,self.python)
            self.assertFalse(result['FileGDB'])
            self.assertFalse(result['ESRI Shapefile preview'])

if __name__ == '__main__':
    unittest.main()
