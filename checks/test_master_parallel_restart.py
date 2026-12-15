"""Focused restart checks: real locks, fast-forward, preserved receipts/allowance."""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

import substancenet_master_resume_parallel as restart


class ParallelRestartTests(unittest.TestCase):
    def test_does_not_stop_another_workflow(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "state"
            (state / "execution").mkdir(parents=True)
            (state / "execution" / "active.json").write_text(json.dumps({"phase": "storage_cleanup"}))
            with (state / "supervisor.lock").open("a+b") as owned:
                fcntl.flock(owned.fileno(), fcntl.LOCK_EX)
                with self.assertRaisesRegex(RuntimeError, "Another workflow"):
                    restart.acquire_after_stop(root, root, state, sys.executable, 1)
            self.assertFalse((state / "stop.json").exists())

    def test_real_bootstrap_stops_updates_and_resumes_without_reset(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            origin, seed, checkout = (root / name for name in ("origin.git", "seed", "checkout"))
            runtime, state = root / "runtime", root / "state"
            runtime.mkdir()
            (state / "execution").mkdir(parents=True)
            state.joinpath("execution", "active.json").write_text(json.dumps({"phase": "parquet_master"}))
            state.joinpath("spending.sqlite3").write_bytes(b"existing $3.99 ledger\n")
            state.joinpath("validated.jsonl").write_bytes(b"existing validated receipts\n")
            (state / "parquet-master").mkdir()
            (state / "parquet-master" / "latest.json").write_text(json.dumps({
                "task_mode": "parquet-master", "run_id": "existing-run", "task_key": "existing-task",
                "snapshot": "custom-snapshot", "input_revision": "a" * 40,
                "work_directory": str(root / "custom-data" / "parquet-master" / "existing-task")}))
            environment = dict(os.environ, TEST_MASTER_STATE=str(state), TEST_MASTER_RESULT=str(root / "resumed.json"))

            def git(directory, *arguments):
                subprocess.run(["git", "-C", str(directory), *arguments],
                               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

            subprocess.run(["git", "init", "--bare", "-q", str(origin)], check=True)
            subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
            git(seed, "config", "user.name", "Test")
            git(seed, "config", "user.email", "test@example.invalid")
            runner = textwrap.dedent('''\
                import json,os,sys
                from pathlib import Path
                state=Path(os.environ['TEST_MASTER_STATE'])
                if '--stop' in sys.argv:
                    (state/'stop.json').write_text('{}')
                else:
                    Path(os.environ['TEST_MASTER_RESULT']).write_text(json.dumps({'argv':sys.argv,'version':VERSION}))
                ''')
            (seed / "substancenet_master.py").write_text("VERSION=1\n" + runner)
            (seed / "master_controls.json").write_text(json.dumps({
                "version": 1, "action": "run", "budget_epoch": "parquet-master-v1", "budget_usd": 30, "project_budget_usd": 200}))
            (seed / "OVERRIDES.md").write_text("## Supervisor Settings\n\n| Setting | Value |\n|---|---|\n\n## Instructions\n")
            (seed / "unrelated.txt").write_text("original\n")
            git(seed, "add", ".")
            git(seed, "commit", "-qm", "old runner")
            git(seed, "remote", "add", "origin", str(origin))
            git(seed, "push", "-q", "origin", "main")
            subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(checkout)], check=True)
            (checkout / "unrelated.txt").write_text("preserve this local edit\n")
            (seed / "substancenet_master.py").write_text("VERSION=2\n" + runner)
            git(seed, "add", "substancenet_master.py")
            git(seed, "commit", "-qm", "parallel runner")
            git(seed, "push", "-q", "origin", "main")

            (runtime / "substancenet_execution_state.py").write_text(
                "import os\ndef canonical_repository_identity(url): return url\n"
                "def state_path(identity): return os.environ['TEST_MASTER_STATE']\n")
            (runtime / "substancenet_census_auth.py").write_text(
                "from contextlib import contextmanager\n@contextmanager\n"
                "def census_git_authentication(repository,state_directory,environment=None):\n    yield {}\n")
            (runtime / "substancenet_census_controls.py").write_text(
                "class CensusControls:\n"
                "    def __init__(self, repository, state_directory): self.state = state_directory\n"
                "    def poll(self, fetch=False):\n"
                "        assert fetch is False\n"
                "        (self.state / 'credentials-loaded').write_text('existing private loader')\n"
                "        return {}\n")
            holder_code = textwrap.dedent('''\
                import fcntl,os,time
                from pathlib import Path
                state=Path(os.environ['TEST_MASTER_STATE'])
                with (state/'supervisor.lock').open('a+b') as handle:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
                    (state/'holder-ready').touch()
                    while not (state/'stop.json').exists(): time.sleep(.02)
                ''')
            holder = subprocess.Popen([sys.executable, "-c", holder_code], env=environment)
            try:
                deadline = time.monotonic() + 5
                while not (state / "holder-ready").exists() and time.monotonic() < deadline:
                    time.sleep(.02)
                self.assertTrue((state / "holder-ready").exists())
                completed = subprocess.run(
                    [sys.executable, "-", "--repo", str(checkout), "--runtime", str(runtime), "--wait-seconds", "5"],
                    input=Path(restart.__file__).read_text(), text=True, capture_output=True,
                    env=environment, timeout=20)
                self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
                result = json.loads((root / "resumed.json").read_text())
                self.assertEqual(result["version"], 2)
                self.assertNotIn("--new-run", result["argv"])
                self.assertNotIn("--budget-usd", result["argv"])
                self.assertEqual(result["argv"][result["argv"].index("--snapshot") + 1], "custom-snapshot")
                self.assertEqual(result["argv"][result["argv"].index("--input-revision") + 1], "a" * 40)
                self.assertEqual(result["argv"][result["argv"].index("--production-root") + 1], str(root / "custom-data"))
                self.assertEqual((checkout / "unrelated.txt").read_text(), "preserve this local edit\n")
                self.assertEqual((state / "spending.sqlite3").read_bytes(), b"existing $3.99 ledger\n")
                self.assertEqual((state / "validated.jsonl").read_bytes(), b"existing validated receipts\n")
                self.assertEqual((state / "credentials-loaded").read_text(), "existing private loader")
            finally:
                if holder.poll() is None:
                    holder.terminate()
                holder.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
