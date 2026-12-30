"""Offline scheduler installation tests in disposable home directories."""
import contextlib
import fcntl
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import apply_drain as installer
from apply_format_support import AGENT, STATE, TASK, destination, digest


class Archive(dict):
    def read(self, name):
        return self[name]


class Installation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.log = io.StringIO()
        redirection = contextlib.redirect_stdout(self.log)
        redirection.__enter__()
        self.addCleanup(redirection.__exit__, None, None, None)
        self.lock = self.put(STATE / 'supervisor.lock')
        self.master = STATE / 'parquet-master'
        self.stop = self.put(self.master / 'stop.json', b'{}')
        self.put(self.master / TASK / 'next-agent/controller.lock')
        self.put(self.master / 'latest.json', json.dumps(dict(
            task_key=TASK, work_directory=str(self.home / 'work'))).encode())
        self.workerlock = self.put('work/.parallel-coordinator.lock')
        self.ledger = self.put('work/ledger', b'do not touch')
        self.archive = Archive()
        self.files = {}
        self.dispatch = self.add(installer.DISPATCH, b'old = 1\n', b'updated = 2\n')
        self.dispatch.chmod(0o640)
        self.supervisor = self.add(installer.SUPERVISOR, b'x = 0\n', b'x = 1\n')
        self.guide = self.add(f'runtime/{AGENT}/AGENTS.md', b'previous', b'new')
        self.drain = self.add('runtime/SubstanceNet/substancenet_master_drain.py', None, b'active = True\n')
        self.before = self.snapshot()
        probe = patch.object(installer, 'preflight')
        self.probe = probe.start()
        self.addCleanup(probe.stop)

    def put(self, name, data=b''):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def add(self, key, old, new):
        path = self.home / destination(key)
        if old is not None:
            self.put(path, old)
        self.archive[key] = new
        self.files[key] = dict(before=digest(old), after=digest(new))
        return path

    def snapshot(self):
        return {k:installer.current(self.home / destination(k)) for k in self.files}

    def deploy(self, apply=True, rollback=None, sync_reports=False):
        self.archive[installer.MANIFEST] = json.dumps(dict(version=1, files=self.files)).encode()
        installer.deploy(self.archive, self.home, apply, rollback, sync_reports)

    def backups(self):
        return list(self.home.glob(installer.PREFIX + '*'))

    def tearDown(self):
        self.assertEqual(self.ledger.read_bytes(), b'do not touch')
        self.assertFalse(list(self.home.glob('.substancenet-drain-*')))
        self.assertFalse(list(self.home.rglob('.sn-format-*')))

    def test_check_apply_repeat_rollback(self):
        self.deploy(False)
        self.assertEqual(self.snapshot(), self.before)
        self.assertFalse(self.backups())
        self.deploy()
        after = self.snapshot()
        self.assertTrue(all(after[k] == self.archive[k] for k in after))
        self.assertEqual(self.dispatch.stat().st_mode & 0o777, 0o640)
        self.deploy()
        saved, = self.backups()
        self.assertEqual(saved.stat().st_mode & 0o777, 0o700)
        self.deploy(False, saved)
        self.assertEqual(self.snapshot(), after)
        self.deploy(True, saved)
        self.assertEqual(self.snapshot(), self.before)
        self.deploy(True, saved)
        self.assertEqual(self.snapshot(), self.before)
        self.assertEqual(self.stop.read_bytes(), b'{}')

    def test_merged_dispatcher(self):
        old = b'local = 3\nold = 1\n'
        new = b'local = 3\nupdated = 2\n'
        self.files[installer.DISPATCH]['variants'] = [
            dict(before=digest(old), after=digest(new),
                 edits=[dict(start=1, stop=2, insert=['updated = 2\n'])])]
        self.dispatch.write_bytes(old)
        self.deploy()
        self.assertEqual(self.dispatch.read_bytes(), new)
        self.deploy()
        saved, = self.backups()
        self.deploy(rollback=saved)
        self.assertEqual(self.dispatch.read_bytes(), old)
        self.files[installer.DISPATCH]['variants'][0]['edits'][0]['insert'] = ['wrong = True\n']
        with self.assertRaisesRegex(ValueError, 'Unexpected merged result'):
            self.deploy()
        self.assertEqual(self.dispatch.read_bytes(), old)

    def test_explicit_sync(self):
        with patch('reconcile_reporting.reconcile') as sync:
            self.deploy(False)
            sync.assert_not_called()
            self.deploy(sync_reports=True)
            sync.assert_called_once_with(self.home)
            with self.assertRaises(ValueError):
                self.deploy(False, sync_reports=True)

    def test_sync_concurrent_edit(self):
        def concurrent(home):
            self.supervisor.write_bytes(b'new_owner_edit = True')
        with patch('reconcile_reporting.reconcile', side_effect=concurrent):
            with self.assertRaisesRegex(ValueError, 'Unrecognized'):
                self.deploy(sync_reports=True)
        self.assertEqual(self.supervisor.read_bytes(), b'new_owner_edit = True')
        self.assertEqual(self.dispatch.read_bytes(), self.before[installer.DISPATCH])
        self.assertFalse(self.backups())

    def test_stopped_state_and_locks(self):
        for path in (self.lock, self.workerlock):
            with path.open('rb') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                with self.assertRaisesRegex(ValueError, 'busy'):
                    self.deploy()
        self.stop.unlink()
        with self.assertRaisesRegex(ValueError, 'Stop the controller'):
            self.deploy()
        self.assertFalse(self.backups())

    def test_unknown_code_and_package_tampering(self):
        for path in (self.supervisor, self.dispatch, self.drain):
            old = installer.current(path)
            path.write_bytes(b'local = 3')
            before = self.snapshot()
            with self.assertRaisesRegex(ValueError, 'Unrecognized version'):
                self.deploy()
            self.assertEqual(self.snapshot(), before)
            if old is None:
                path.unlink()
            else:
                path.write_bytes(old)
        self.archive[installer.DISPATCH] += b'# changed'
        with self.assertRaisesRegex(ValueError, 'Unexpected package'):
            self.deploy()
        self.assertFalse(self.backups())

    def test_invalid_backup_or_owner_edits(self):
        self.deploy()
        saved, = self.backups()
        self.supervisor.write_bytes(b'owner = True')
        with self.assertRaisesRegex(ValueError, 'Edited since'):
            self.deploy(rollback=saved)
        self.supervisor.write_bytes(self.archive[installer.SUPERVISOR])
        (saved / installer.SUPERVISOR).write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'Corrupt backup'):
            self.deploy(rollback=saved)
        self.assertEqual(self.dispatch.read_bytes(), self.archive[installer.DISPATCH])

    def test_failed_import_leaves_sources_untouched(self):
        self.probe.side_effect = ValueError('bad import')
        with self.assertRaisesRegex(ValueError, 'bad import'):
            self.deploy()
        self.assertFalse(self.backups())
        self.assertEqual(self.snapshot(), self.before)

    def test_failure_after_first_write(self):
        real = installer.commit
        def interrupt(change):
            if change.path == self.supervisor:
                raise OSError('cannot write')
            real(change)
        with patch.object(installer, 'commit', side_effect=interrupt):
            with self.assertRaisesRegex(OSError, 'cannot write'):
                self.deploy()
        self.assertEqual(self.snapshot(), self.before)


class ImportCheck(unittest.TestCase):
    def test_staged_imports_have_precedence(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            package = root / AGENT / 'next_agent'
            package.mkdir(parents=True)
            (package / '__init__.py').touch()
            (package / 'retained.py').write_text('unchanged = True\n')
            app = root / 'SubstanceNet'
            app.mkdir()
            (app / 'pyarrow').mkdir()
            (app / 'pyarrow/__init__.py').touch()
            (app / 'pyarrow/parquet.py').touch()
            (app / 'substancenet_master_data.py').write_text("_FORMAT_READER_DEFINITIONS = {'native_extra'}")
            python = root / 'substancenet-parquet/bin/python'
            python.parent.mkdir(parents=True)
            python.symlink_to(sys.executable)
            changes = []
            files = {package / 'supervisor.py': b'from .retained import unchanged\nlaunch = unchanged',
                     app / 'substancenet_master_dispatch.py': b'run = discover_configurations = True',
                     app / 'substancenet_master_ready_index.py': b'ReadyIndex = True',
                     app / 'substancenet_master_receipt_map.py': b'open_map = True',
                     app / 'substancenet_master_drain.py': b'drain_families = True'}
            for path, data in files.items():
                path.write_text('raise RuntimeError("old module")')
                changes.append(installer.Change(path.name, path, None, data, 0o600))
            installer.preflight(root, changes)
            with self.assertRaisesRegex(ValueError, 'Staged import'):
                installer.preflight(root, changes[:-1])
            self.assertFalse(list(root.rglob('__pycache__')))
            self.assertFalse(list(root.glob('.sn-drain-*')))


if __name__ == '__main__':
    unittest.main()
