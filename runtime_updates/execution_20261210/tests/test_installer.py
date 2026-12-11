"""Offline installer tests. No model calls or network access."""
import fcntl
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

INSTALLER_PATH = Path(__file__).resolve().parents[1] / "install_execution_update.py"
SPEC = importlib.util.spec_from_file_location("install_execution_update", INSTALLER_PATH)
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.runtime = self.root / "runtime"
        self.repo = self.root / "repo"
        self.package = self.root / "package"
        self.home = self.root / "home"
        for directory in (self.runtime, self.repo, self.package, self.home):
            directory.mkdir()
        subprocess.run(["git", "init", "--quiet", str(self.repo)], check=True)
        subprocess.run(["git", "-C", str(self.repo), "remote", "add", "origin",
                        "git@github.com:LukeJamesMiller/SubstanceNet.git"], check=True)
        self.patch_home = mock.patch.object(installer.Path, "home", return_value=self.home)
        self.patch_home.start()
        self.addCleanup(self.patch_home.stop)
        self.state = installer.resolve_state_directory(self.repo)
        self.state.mkdir(parents=True)
        self.ledger = self.state / "spending.sqlite3"
        self.ledger.write_bytes(b"existing charge ledger is untouched\x00\xff")
        self.supervisor = self.runtime / "substancenet_supervisor.py"
        self.supervisor.write_bytes(b"# User's locally patched supervisor\nTOKEN_ALIAS = 'preserve'\n")
        self.budget = self.runtime / "substancenet_budget.py"
        self.budget.write_bytes(b"# Existing budget implementation\n")
        self.payload = {
            "substancenet_run.py": b"def main():\n    return 0\n",
            "substancenet_workflows.py": b"STATE = 'ready'\n",
            "substancenet_recipes.py": b"RECIPES = []\n",
            "substancenet_worker_capacity.py": b"CAPACITY = {}\n",
            "substancenet_worker_coordination.py": b"COORDINATION = {}\n",
            "adapters/wonder.py": b"print('fixture only')\n",
            "execution_update/README.md": b"Execution update documentation.\n",
        }
        self.write_package()

    def write_package(self):
        manifest = {"version": installer.VERSION, "files": {}}
        for name, data in self.payload.items():
            path = self.package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            manifest["files"][name] = {"sha256": hashlib.sha256(data).hexdigest(), "mode": 0o600}
        (self.package / installer.MANIFEST_NAME).write_text(json.dumps(manifest))

    def install(self, **kwargs):
        return installer.install(self.runtime, self.repo, self.package, **kwargs)

    def test_installs_preserving_supervisor_companions_ledger_and_checkout(self):
        existing = {p: p.read_bytes() for p in (self.supervisor, self.budget, self.ledger)}
        result = self.install()
        self.assertEqual(result["state"], "installed")
        for name, data in self.payload.items():
            self.assertEqual((self.runtime / name).read_bytes(), data)
        for path, content in existing.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertFalse((self.repo / "STATUS.md").exists())

    def test_repeat_install_is_noop(self):
        self.install()
        timestamps = {name: (self.runtime / name).stat().st_mtime_ns for name in self.payload}
        result = self.install()
        self.assertEqual(result["state"], "already_installed")
        self.assertIsNone(result["backup"])
        for name, timestamp in timestamps.items():
            self.assertEqual((self.runtime / name).stat().st_mtime_ns, timestamp)

    def test_upgrade_saves_previous_execution_files(self):
        self.install()
        previous = (self.runtime / "substancenet_run.py").read_bytes()
        self.payload["substancenet_run.py"] = b"def main():\n    return 1\n"
        self.write_package()
        result = self.install()
        self.assertEqual((Path(result["backup"]) / "substancenet_run.py").read_bytes(), previous)
        self.assertEqual((self.runtime / "substancenet_run.py").read_bytes(), self.payload["substancenet_run.py"])

    def test_dry_run_does_not_change_runtime(self):
        names = sorted(path.name for path in self.runtime.iterdir())
        result = self.install(dry_run=True)
        self.assertEqual(result["state"], "validated")
        self.assertEqual(sorted(path.name for path in self.runtime.iterdir()), names)

    def test_held_legacy_lock_stops_installation(self):
        with (self.state / "supervisor.lock").open("a+b") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(installer.InstallationError, "agent is running"):
                self.install()
        self.assertFalse((self.runtime / "substancenet_run.py").exists())

    def test_checksum_mismatch_does_not_install(self):
        (self.package / "substancenet_run.py").write_bytes(b"raise RuntimeError()\n")
        with self.assertRaisesRegex(installer.InstallationError, "checksum mismatch"):
            self.install()
        self.assertFalse((self.runtime / "substancenet_run.py").exists())

    def test_manifest_cannot_replace_preserved_modules_or_escape(self):
        for name in ("substancenet_supervisor.py", "adapters/substancenet_budget.py", "../outside.py", "/tmp/outside.py"):
            with self.subTest(name=name):
                path = self.package / installer.MANIFEST_NAME
                manifest = json.loads(path.read_text())
                manifest["files"][name] = {"sha256": "0" * 64}
                path.write_text(json.dumps(manifest))
                with self.assertRaisesRegex(installer.InstallationError, "unsupported destination"):
                    self.install()
                self.write_package()

    def test_destination_symlink_is_rejected(self):
        target = self.root / "outside.py"
        target.write_text("PRESERVED = True\n")
        (self.runtime / "substancenet_run.py").symlink_to(target)
        with self.assertRaises(installer.InstallationError):
            self.install()
        self.assertEqual(target.read_text(), "PRESERVED = True\n")

    def test_destination_parent_symlink_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.runtime / "adapters").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(installer.InstallationError, "parent is not a real directory"):
            self.install()
        self.assertEqual(list(outside.iterdir()), [])

    def test_failed_install_rolls_back_every_touched_file(self):
        self.install()
        previous = {name: (self.runtime / name).read_bytes() for name in self.payload}
        self.payload["substancenet_workflows.py"] = b"STATE = 'updated'\n"
        self.payload["substancenet_recipes.py"] = b"RECIPES = [1]\n"
        self.payload["adapters/new.py"] = b"EXTRA = True\n"
        self.write_package()
        real_write = installer.atomic_write
        injected = []

        def fail_once(destination, *args, **kwargs):
            if destination == self.runtime / "substancenet_workflows.py" and not injected:
                injected.append(True)
                raise OSError("injected disk failure")
            return real_write(destination, *args, **kwargs)

        with mock.patch.object(installer, "atomic_write", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "injected disk failure"):
                self.install()
        for name, data in previous.items():
            self.assertEqual((self.runtime / name).read_bytes(), data)
        self.assertFalse((self.runtime / "adapters/new.py").exists())

    def test_origin_identity_matches_existing_runtime(self):
        expected = "github.com/lukejamesmiller/substancenet"
        for url in ("git@github.com:LukeJamesMiller/SubstanceNet.git",
                    "https://github.com/LukeJamesMiller/SubstanceNet",
                    "ssh://git@github.com/LukeJamesMiller/SubstanceNet.git"):
            self.assertEqual(installer.canonical_repository_identity(url), expected)
        self.assertEqual(self.state.name, hashlib.sha256(expected.encode()).hexdigest()[:16])


if __name__ == "__main__":
    unittest.main()
