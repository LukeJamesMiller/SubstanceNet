#!/usr/bin/env python3
"""Update the master safely, optionally resuming the same run.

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
import re
import subprocess
import sys
import time


GENERATED_REPORT_PATHS = (
    "MASTER_PROGRESS.md",
    "STATUS.md",
    "master/first-2025-12/progress.json",
)


def safe_git_error(stderr, environment=None):
    """Keep bounded merge diagnostics without credentials or remote URLs."""
    text = str(stderr or "")
    for name, value in sorted((environment or os.environ).items(), key=lambda item: -len(str(item[1]))):
        if value and re.search(r"KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL|AUTHORIZATION|ASKPASS", name, re.I):
            text = text.replace(str(value), "[redacted]")
    text = re.sub(r"[A-Za-z][A-Za-z0-9+.-]*://[^\s<>'\"]+", "[remote URL redacted]", text)
    text = re.sub(r"(?:[\w.+-]+@)?[A-Za-z0-9.-]+\.[A-Za-z]{2,}:[^\s<>'\"]+",
                  "[remote URL redacted]", text)
    text = re.sub(r"(?im)\b(authorization|password|token|secret|credential)\s*[:=][^\r\n]*",
                  r"\1: [redacted]", text)
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text)
    lines = text.strip().splitlines()
    bounded = "\n".join(lines[:24])
    if len(lines) > 24 or len(bounded) > 4000:
        return bounded[:4000] + "\n[additional Git diagnostics omitted]"
    return bounded


def run_git(repository, *arguments, environment=None):
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        env=environment, text=True, capture_output=True, timeout=180,
    )
    if result.returncode:
        message = (
            f"Git {arguments[0]} failed (exit {result.returncode}). "
            "Existing edits and history were preserved. Inspect git status before retrying."
        )
        if arguments[0] == "merge":
            detail = safe_git_error(result.stderr, environment)
            if detail:
                message += "\n" + detail
        raise RuntimeError(message)
    return result.stdout.strip()


def preserve_generated_reports(repository, environment=None):
    """Stash only the three generated reports; retain the stash for recovery."""
    tracked = run_git(repository, "diff", "--name-only", "--", *GENERATED_REPORT_PATHS,
                      environment=environment).splitlines()
    untracked = run_git(repository, "ls-files", "--others", "--exclude-standard", "--",
                        *GENERATED_REPORT_PATHS, environment=environment).splitlines()
    changed = set(tracked) | set(untracked)
    paths = [path for path in GENERATED_REPORT_PATHS if path in changed]
    if not paths:
        return None
    previous = run_git(repository, "stash", "list", "--format=%H", "--max-count=1",
                       environment=environment)
    name = "substancenet-master-restart-reports-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    run_git(repository, "stash", "push", "--include-untracked", "--message", name, "--", *paths,
            environment=environment)
    saved = run_git(repository, "rev-parse", "refs/stash", environment=environment)
    if saved == previous:
        raise RuntimeError("Generated report preservation did not create a new stash; checkout update stopped.")
    print(f"Saved generated report edits in stash@{{0}} ({saved}): {name}\n"
          f"Preserved paths: {', '.join(paths)}\n"
          "The report stash remains available for recovery; it is not applied automatically.", flush=True)
    return {"commit": saved, "name": name, "paths": paths}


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


def effective_owner_controls(repository, state_directory):
    # This helper can be bootstrapped from /tmp before the new module exists.
    # Import only after the checkout update, using the installed repository.
    repository_path = str(repository)
    if repository_path not in sys.path:
        sys.path.insert(0, repository_path)
    importlib.invalidate_caches()
    owner_controls = importlib.import_module("substancenet_master_controls")
    defaults = json.loads(run_git(repository, "show", "origin/main:master_controls.json"))
    markdown = run_git(repository, "show", "origin/main:OVERRIDES.md")
    return owner_controls.resolve_controls(
        defaults, owner_controls.parse_markdown_controls(markdown), state_directory)["controls"]


def load_private_runtime_credentials(repository, state_directory):
    # Reuse the same private loader as the supervisor. A fresh shell may not
    # inherit the credential variables used in an earlier terminal.
    controls = importlib.import_module("substancenet_census_controls")
    controls.CensusControls(repository, state_directory).poll(fetch=False)


def update_checkout(repository, state_directory, authentication, *, allow_paused=False, update_only=False):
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
        preserve_generated_reports(repository, environment=environment)
        run_git(repository, "merge", "--ff-only", "--no-autostash", "origin/main", environment=environment)
    if update_only:
        return run_git(repository, "rev-parse", "HEAD")
    controls = effective_owner_controls(repository, state_directory)
    if controls.get("action") not in {"run", "pause", "stop"}:
        raise RuntimeError("The updated master controls contain an invalid action; no run was started.")
    if controls.get("action") != "run" and not (allow_paused and controls.get("action") == "pause"):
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
    parser.add_argument("--allow-paused", action="store_true", help="Permit loading the updated supervisor under an existing pause control. Model work remains paused until the control requests run.")
    parser.add_argument("--update-only", action="store_true", help="Install the update and leave the master stopped. No supervisor launch, paid request or new run allowance.")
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
        load_private_runtime_credentials(repository, state_directory)
        task_arguments = resume_task_arguments(state_directory)
        commit = update_checkout(repository, state_directory, authentication,
                                 allow_paused=arguments.allow_paused, update_only=arguments.update_only)
        if arguments.update_only:
            print(f"Updated to {commit[:12]}. Master left stopped; existing work, run and spending ledger retained.", flush=True)
            return 0
        action = effective_owner_controls(repository, state_directory).get("action")
        print(f"Updated to {commit[:12]}. " + (
            "Loading the existing master under the current pause; no new model work is admitted."
            if action == "pause" else "Resuming the existing master run and its remaining allowance."), flush=True)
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
