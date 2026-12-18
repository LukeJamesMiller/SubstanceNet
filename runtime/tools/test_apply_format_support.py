"""Use a disposable owner installation. No network or models."""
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apply_format_support as installer


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "home"
        self.pkg = self.home / "update"
        self.control = self.home / installer.STATE
        self.master = self.control / "parquet-master"
        self.stop = self.master / "stop.json"
        self.locks = (self.control / "supervisor.lock",
                      self.master / installer.TASK / "next-agent/controller.lock",
                      self.home / "bulk" / ".parallel-coordinator.lock")
        self.write(self.stop, b'{}')
        for lock in self.locks:
            self.write(lock, b'controller receipt')
        self.write(self.master / "latest.json", json.dumps({
            'task_key': installer.TASK, 'work_directory': str(self.home / 'bulk')
        }).encode())
        self.ledger = self.master / "ledger"
        self.write(self.ledger, b'untouched')
        self.files = {}
        self.contract = self.add('AGENTS.md', b"old contract", b"new contract")
        self.prompt = self.add(f"runtime/{installer.AGENT}/AGENTS.md", b"old prompt", b"new prompt")
        self.reader = self.add("runtime/SubstanceNet/substancenet_master_native_extra.py", None, b"X = 3\n")
        self.worker = self.add(f"runtime/{installer.AGENT}/next_agent/agent.py",
                               b"X = 1\n\n\n\nY = 2\n", b"X = 3\n\n\n\nY = 2\n")
        self.worker.chmod(0o640)
        self.data = {f: f.read_bytes() for f in [self.ledger, self.stop, *self.locks]}
        self.pristine = self.snapshot()

    @staticmethod
    def write(path, content):
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(content)

    def add(self, key, before, after):
        path = self.home / installer.destination(key)
        if before is not None:
            self.write(path, before)
            self.write(self.pkg / 'base' / key, before)
        self.write(self.pkg / key, after)
        self.files[key] = dict(before=installer.digest(before), after=installer.digest(after))
        self.manifest()
        return path

    def manifest(self):
        self.write(self.pkg / installer.MANIFEST, json.dumps(dict(version=1,files=self.files)).encode())

    def snapshot(self):
        return {p: installer.current(p) for p in [self.reader, self.contract, self.prompt, self.worker]}

    def change(self, apply=True, rollback=None):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            installer.deploy(self.pkg, self.home, apply, rollback)
        return log.getvalue()

    def backups(self):
        return list(self.home.glob(installer.BACKUP_PREFIX + "*"))

    def tearDown(self):
        for path, contents in self.data.items():
            if path != self.stop or path.exists():
                self.assertEqual(path.read_bytes(), contents)
        self.assertFalse(list(self.home.rglob('.sn-format-*')))

    def test_dry_run_apply_repeat_and_rollback(self):
        self.assertIn('4',self.change(apply=False))
        self.assertEqual(self.snapshot(),self.pristine)
        self.assertFalse(self.backups())
        self.change()
        self.assertEqual(self.contract, self.home / 'SubstanceNet/AGENTS.md')
        self.assertEqual(self.prompt, self.home / installer.AGENT / 'AGENTS.md')
        self.assertEqual(self.reader.read_bytes(), b'X = 3\n')
        self.assertEqual(self.worker.stat().st_mode & 0o777, 0o640)
        self.assertIn("install: 0", self.change())
        backup, = self.backups()
        self.assertEqual(backup.stat().st_mode & 0o777, 0o700)
        self.assertIn('restore: 4',self.change(False, backup))
        self.assertTrue(self.reader.is_file())
        self.change(True, backup)
        self.assertEqual(self.snapshot(),self.pristine)
        self.assertIn('restore: 0',self.change(True, backup))

    def test_merge_local_edits_and_restore_them(self):
        edited = b"X = 1\n\n\n\nY = 7\n"
        self.worker.write_bytes(edited)
        self.change()
        self.assertEqual(self.worker.read_bytes(), edited.replace(b'X = 1',b'X = 3'))
        self.assertIn("install: 0", self.change())
        self.change(True, self.backups()[0])
        self.assertEqual(self.worker.read_bytes(), edited)

    def test_conflict_stops_whole_package(self):
        self.worker.write_bytes(b"X = 9\n\n\n\nY = 2\n")
        self.prompt.write_bytes(b"local conflict")
        existing = self.snapshot()
        with self.assertRaisesRegex(ValueError, "Conflict") as exc:
            self.change()
        self.assertIn(str(self.worker), str(exc.exception))
        self.assertIn(str(self.prompt), str(exc.exception))
        self.assertFalse(self.backups())
        self.assertEqual(self.snapshot(), existing)

    def test_new_file_collision(self):
        self.reader.write_bytes(b"local")
        with self.assertRaisesRegex(ValueError, "Unexpected local"):
            self.change()
        self.assertEqual(self.reader.read_bytes(), b"local")

    def test_locks_and_owner_control(self):
        for lock in self.locks:
            with lock.open('rb') as handle:
                fcntl.flock(handle, fcntl.LOCK_EX)
                with self.assertRaisesRegex(ValueError, "busy"):
                    self.change()
        self.stop.unlink()
        with self.assertRaisesRegex(ValueError, "Stop the controller"):
            self.change()
        self.assertEqual(self.snapshot(),self.pristine)

    def test_symlink_escape(self):
        self.reader.symlink_to(self.ledger)
        with self.assertRaisesRegex(ValueError, "linked"):
            self.change()
        self.assertFalse(self.backups())

    def test_reject_unrelated_and_private_targets(self):
        for path in ('runtime/SubstanceNet/../../AGENTS.md',
                     'runtime/SubstanceNet/.git/config',
                     'runtime/SubstanceNet/substancenet_master_lehd_source_pairs.py',
                     f'runtime/{installer.AGENT}/next_agent/historical_fixes.py',
                     'runtime/.substancenet-runtime/settings.json'):
            with self.assertRaises(ValueError):
                installer.destination(path)

    def test_package_and_base_hashes(self):
        file = self.pkg/'AGENTS.md'
        file.write_bytes(b'unreviewed candidate')
        with self.assertRaisesRegex(ValueError, 'differs'):
            self.change()
        file.write_bytes(b'new contract')
        self.contract.write_bytes(b'edited')
        (self.pkg/'base/AGENTS.md').write_bytes(b'new base')
        with self.assertRaisesRegex(ValueError, "Unexpected local"):
            self.change()
        self.assertFalse(self.backups())

    def test_refuse_syntax_errors(self):
        self.add("runtime/SubstanceNet/substancenet_master_native_extra.py",None,b"syntax error!")
        with self.assertRaises(SyntaxError):
            self.change()
        self.assertFalse(self.backups())

    def test_partial_write_restores_previous_files(self):
        original = installer.commit
        def fail(item):
            if item.path==self.worker:
                raise OSError("fixture disk error")
            original(item)
        with patch.object(installer,'commit',side_effect=fail):
            with self.assertRaisesRegex(OSError,'disk error'):
                self.change()
        self.assertEqual(self.snapshot(),self.pristine)

    def test_refuse_rollback_after_later_edit(self):
        self.change()
        self.worker.write_bytes(b'local follow-up')
        saved = self.snapshot()
        with self.assertRaisesRegex(ValueError,'Edited since'):
            self.change(True,self.backups()[0])
        self.assertEqual(self.snapshot(),saved)

    def test_inspection_probes_use_data_python_and_system_gdal(self):
        requested = []
        data = str(self.home / "substancenet-parquet/bin/python")

        def probe(command, **options):
            requested.append(command)
            if command[0] == "ogrinfo":
                return subprocess.CompletedProcess(command, 0, b"OpenFileGDB\nESRI Shapefile\n")
            self.assertIn(command[0], (data, "/usr/bin/python3"))
            self.assertEqual(command[1:3], ["-IB", "-c"])
            return subprocess.CompletedProcess(command, int(command[0] == data and "osgeo" in command[-1]))

        with patch.object(installer.subprocess, "run", side_effect=probe), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            installer.dependencies(self.home)
        self.assertNotIn("Unavailable", output.getvalue())
        self.assertIn("/usr/bin/python3", output.getvalue())
        self.assertIn(["ogrinfo", "--formats"], requested)
        for module in ("pypdf", "openpyxl", "xlrd", "pyarrow.parquet"):
            self.assertTrue(any(cmd[0] == data and module in cmd[-1] for cmd in requested))

    def test_missing_optional_readers_are_reported_without_install(self):
        with patch.object(installer.subprocess, "run", side_effect=FileNotFoundError), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            installer.dependencies(self.home)
        messages = output.getvalue()
        self.assertEqual(messages.count("Unavailable"), 7)
        for dependency in ("openpyxl", "pypdf", "xlrd==2.0.2", "pyarrow==20.0.0", "python3-gdal", "gdal-bin"):
            self.assertIn(dependency, messages)
        self.assertFalse(self.backups())
        self.assertEqual(self.snapshot(), self.pristine)


if __name__ == "__main__":
    unittest.main()
