#!/usr/bin/env python3
"""Stop the active master safely, update its checkout, and resume the same run.

This bootstrap uses only the existing runtime and standard library. It may be
executed from ``git show origin/main:substancenet_master_resume_parallel.py``
before the old checkout has been updated. No spending ledger is edited.
"""
from __future__ import annotations

import argparse
import fcntl
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def run_git(repository, *arguments, environment=None):
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        env=environment, text=True, capture_output=True, timeout=180,
    )
    if result.returncode:
        raise RuntimeError(
            f"Git {arguments[0]} failed (exit {result.returncode}). "
            "Existing edits and history were preserved. Inspect git status before retrying."
        )
    return result.stdout.strip()


def read_json(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def resume_task_arguments(state_directory):
    """Carry the stopped task's exact snapshot, evidence revision and data root."""
    receipt = read_json(state_directory / "parquet-master" / "latest.json")
    if not receipt:
        return []
    if receipt.get("task_mode") != "parquet-master":
        raise RuntimeError("The latest receipt does not identify a master task; no different task was started.")
    snapshot, revision = receipt.get("snapshot"), receipt.get("input_revision")
    work = Path(receipt.get("work_directory", ""))
    if (not isinstance(snapshot, str) or not snapshot or not isinstance(revision, str)
            or not work.is_absolute() or work.parent.name != "parquet-master"
            or work.name != receipt.get("task_key")):
        raise RuntimeError("The stopped task receipt lacks its exact resume parameters; no default task was substituted.")
    return ["--snapshot", snapshot, "--input-revision", revision,
            "--production-root", str(work.parent.parent)]


def acquire_after_stop(repository, runtime, state_directory, python, wait_seconds):
    """Hold the actual supervisor lock before changing any working files."""
    state_directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    lock_path = state_directory / "supervisor.lock"
    if lock_path.is_symlink():
        raise RuntimeError("The supervisor lock must be an ordinary file.")
    handle = lock_path.open("a+b")
    try:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except BlockingIOError:
            active = read_json(state_directory / "execution" / "active.json")
            if active.get("phase") != "parquet_master":
                raise RuntimeError("Another workflow holds the supervisor lock; it was not stopped.")

        print("Requesting the current master to stop; completed table receipts are retained.", flush=True)
        subprocess.run(
            [python, str(repository / "substancenet_master.py"),
             "--repo", str(repository), "--runtime", str(runtime), "--stop"],
            check=True, timeout=60,
        )
        deadline = time.monotonic() + wait_seconds
        next_report = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return handle
            except BlockingIOError:
                if time.monotonic() >= next_report:
                    print("Waiting for the current master to release its supervisor lock.", flush=True)
                    next_report = time.monotonic() + 10
                time.sleep(0.25)
        raise RuntimeError("The master has not released its lock. No checkout update or new run was started.")
    except BaseException:
        handle.close()
        raise


def update_checkout(repository, state_directory, authentication):
    """Fast-forward only; preserve unrelated dirty files and any divergence."""
    if run_git(repository, "branch", "--show-current") != "main":
        raise RuntimeError("The existing checkout must be on main; its branch was not changed.")
    if run_git(repository, "ls-files", "--unmerged"):
        raise RuntimeError("The checkout has an unresolved merge. Its files were preserved.")
    if run_git(repository, "diff", "--cached", "--name-only"):
        raise RuntimeError("The checkout has staged work. Its index was preserved.")
    environment = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    with authentication(repository, state_directory, environment=environment):
        run_git(repository, "fetch", "origin", "main", environment=environment)
        run_git(repository, "merge", "--ff-only", "--no-autostash", "origin/main", environment=environment)
    controls = read_json(repository / "master_controls.json")
    if controls.get("action") != "run":
        raise RuntimeError("Current owner controls do not request run; the updated checkout was left stopped.")
    if controls.get("budget_epoch") != "parquet-master-v1":
        raise RuntimeError("The master accounting epoch changed unexpectedly; no run was started.")
    return run_git(repository, "rev-parse", "HEAD")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.home() / "SubstanceNet")
    parser.add_argument("--runtime", type=Path, default=Path.home() / "substancenet-runtime")
    parser.add_argument("--wait-seconds", type=float, default=180)
    parser.add_argument("--workers", type=int, help="Optional desired workers within the existing configured ceiling.")
    arguments = parser.parse_args(argv)
    if not 0 < arguments.wait_seconds <= 900:
        parser.error("--wait-seconds must be greater than zero and at most 900.")
    if arguments.workers is not None and arguments.workers < 1:
        parser.error("--workers must be positive.")
    repository = arguments.repo.expanduser().resolve()
    runtime = arguments.runtime.expanduser().resolve()
    sys.path.insert(0, str(runtime))
    state = importlib.import_module("substancenet_execution_state")
    authentication = importlib.import_module("substancenet_census_auth").census_git_authentication
    identity = state.canonical_repository_identity(run_git(repository, "remote", "get-url", "origin"))
    state_directory = Path(state.state_path(identity)).expanduser().resolve()
    lock = acquire_after_stop(repository, runtime, state_directory, sys.executable, arguments.wait_seconds)
    try:
        task_arguments = resume_task_arguments(state_directory)
        commit = update_checkout(repository, state_directory, authentication)
        print(f"Updated to {commit[:12]}. Resuming the existing master run and its remaining allowance.", flush=True)
        command = [sys.executable, str(repository / "substancenet_master.py"),
                   "--repo", str(repository), "--runtime", str(runtime), *task_arguments]
        if arguments.workers is not None:
            command += ["--workers", str(arguments.workers)]
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()
    # The existing runner reacquires the shared lock and resumes its journal.
    # There is deliberately no --new-run or budget override.
    os.execv(sys.executable, command)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print("Master restart stopped: " + str(error), file=sys.stderr)
        raise SystemExit(1)
