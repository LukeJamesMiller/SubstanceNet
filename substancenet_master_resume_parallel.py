#!/usr/bin/env python3
"""Update the master safely, optionally resuming the same run.

This bootstrap uses only the existing runtime and standard library. It may be
executed from ``git show origin/main:substancenet_master_resume_parallel.py``
before the old checkout has been updated. No spending ledger is edited.
"""
from __future__ import annotations

import argparse
import ast
import fcntl
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import uuid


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


def write_repair_receipt(directory, receipt):
    path = directory / "receipt.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    temporary.chmod(0o600)
    temporary.replace(path)


def code_repair_path(path):
    """Only runtime code/checks may be deferred; owner inputs stay in place."""
    item = Path(path)
    return (item.suffix == ".py" and ".." not in item.parts and not item.is_absolute()
            and (len(item.parts) == 1 and item.name.startswith("substancenet_")
                 or item.parts[0] == "checks"))


def preserve_local_code_repairs(repository, state_directory, environment=None):
    changed = set(run_git(repository, "diff", "--name-only", environment=environment).splitlines())
    incoming = set(run_git(repository, "diff", "--name-only", "HEAD", "origin/main",
                           environment=environment).splitlines())
    paths = sorted(path for path in changed & incoming if code_repair_path(path))
    if not paths:
        return None
    identifier = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + uuid.uuid4().hex[:10]
    directory = state_directory / "parquet-master" / "update-repairs" / identifier
    directory.mkdir(parents=True, mode=0o700)
    receipt = {"version": 1, "id": identifier, "state": "preserving",
               "base_commit": run_git(repository, "rev-parse", "HEAD", environment=environment),
               "incoming_commit": run_git(repository, "rev-parse", "origin/main", environment=environment),
               "files": []}
    for path in paths:
        source = repository / path
        if source.is_symlink() or source.exists() and not source.is_file():
            raise RuntimeError("Local repair is not an ordinary code file: " + path)
        # Preserve exact bytes separately; run_git is for small textual metadata.
        original = subprocess.run(["git", "-C", str(repository), "show", "HEAD:" + path],
                                  env=environment, capture_output=True, check=True, timeout=30).stdout
        patch = subprocess.run(["git", "-C", str(repository), "diff", "--binary", "HEAD", "--", path],
                               env=environment, capture_output=True, check=True, timeout=30).stdout
        entry = {"path": path, "state": "preserved", "base_file": "files/" + path + ".base",
                 "local_file": "files/" + path + ".local" if source.exists() else None,
                 "patch_file": "files/" + path + ".patch", "incoming_file": None,
                 "local_mode": source.stat().st_mode & 0o777 if source.exists() else None,
                 "base_mode": int(run_git(repository, "ls-tree", "HEAD", "--", path,
                                          environment=environment).split()[0], 8) & 0o777}
        for key, content in (("base_file", original), ("patch_file", patch),
                             ("local_file", source.read_bytes() if source.exists() else None)):
            if content is not None:
                target = directory / entry[key]
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                target.write_bytes(content)
                target.chmod(0o600)
        receipt["files"].append(entry)
    write_repair_receipt(directory, receipt)
    previous = run_git(repository, "stash", "list", "--format=%H", "--max-count=1", environment=environment)
    name = "substancenet-master-local-repairs-" + identifier
    run_git(repository, "stash", "push", "--message", name, "--", *paths, environment=environment)
    saved = run_git(repository, "rev-parse", "refs/stash", environment=environment)
    if saved == previous:
        raise RuntimeError("Local code preservation did not create a new stash; update stopped.")
    receipt.update(state="preserved", stash_commit=saved)
    write_repair_receipt(directory, receipt)
    print(f"Preserved local code repairs in Git object {saved}: {', '.join(paths)}", flush=True)
    return {"directory": directory, "receipt": receipt}


def reconcile_local_code_repairs(repository, saved):
    if saved is None:
        return
    directory, receipt = saved["directory"], saved["receipt"]
    proposed = {}
    for entry in receipt["files"]:
        path = repository / entry["path"]
        local = directory / entry["local_file"] if entry["local_file"] else None
        incoming = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        entry.update(state="deferred", reason="Local and published code require supervisor integration")
        if incoming is not None:
            entry["incoming_file"] = "files/" + entry["path"] + ".incoming"
            snapshot = directory / entry["incoming_file"]
            snapshot.write_bytes(incoming)
            snapshot.chmod(0o600)
        if (local is None and incoming is None or
                local is not None and incoming is not None and local.read_bytes() == incoming):
            entry.update(state="already_present", reason="Published code contains the retained local result")
        elif local is None and incoming == (directory / entry["base_file"]).read_bytes():
            proposed[entry["path"]] = (None, None)
            entry.update(state="reapplied", reason="Retained local deletion applies to unchanged published code")
        elif local is not None and incoming is not None:
            result = subprocess.run(["git", "merge-file", "--stdout", str(directory / entry["incoming_file"]),
                                     str(directory / entry["base_file"]), str(local)], capture_output=True, timeout=30)
            if result.returncode == 0:
                try:
                    ast.parse(result.stdout, filename=entry["path"])
                except (SyntaxError, ValueError, UnicodeError):
                    entry["reason"] = "Merged code needs a syntax repair before application"
                else:
                    entry["merged_file"] = "files/" + entry["path"] + ".merged"
                    merged = directory / entry["merged_file"]
                    merged.write_bytes(result.stdout)
                    merged.chmod(0o600)
                    mode = entry["local_mode"] if entry["local_mode"] != entry["base_mode"] else path.stat().st_mode & 0o777
                    proposed[entry["path"]] = (result.stdout, mode)
                    entry.update(state="reapplied", reason="Local repair merged cleanly with published code")
        if (entry["state"] == "already_present" and local is not None and path.is_file()
                and entry["local_mode"] != entry["base_mode"] and path.stat().st_mode & 0o777 != entry["local_mode"]):
            proposed[entry["path"]] = (incoming, entry["local_mode"])
            entry.update(state="reapplied", reason="Retained executable-mode change accompanies published code")
    if any(entry["state"] == "deferred" for entry in receipt["files"]):
        # Related edits can span modules. Keep a complete published version
        # runnable instead of installing only half of a conflicting repair.
        for entry in receipt["files"]:
            if entry["path"] in proposed:
                entry.update(state="deferred", reason="Related saved edits require integration as one repair")
    else:
        for relative, (content, mode) in proposed.items():
            target = repository / relative
            if content is None:
                target.unlink()
            else:
                target.write_bytes(content)
                target.chmod(mode)
    deferred = [entry["path"] for entry in receipt["files"] if entry["state"] == "deferred"]
    receipt["state"] = "needs_supervisor_integration" if deferred else "reconciled"
    write_repair_receipt(directory, receipt)
    if deferred:
        print("Installed published code. Saved conflicting repairs for supervisor integration: "
              + ", ".join(deferred) + "\nPreserved evidence: " + str(directory / "receipt.json"), flush=True)
    else:
        print("Local code repairs reconciled; their Git stash and private evidence remain available.", flush=True)


def pending_update_repair_candidates(state_directory, work_directory):
    """Make preserved conflicts available to the ordinary repair workflow."""
    result = []
    root = Path(state_directory) / "parquet-master" / "update-repairs"
    for path in sorted(root.glob("*/receipt.json")):
        receipt = read_json(path)
        pending = [entry for entry in receipt.get("files", []) if entry.get("state") in {"deferred", "preserved"}]
        if not pending:
            continue
        destination = Path(work_directory) / "retained-code-repairs" / path.parent.name
        if not (destination / "receipt.json").is_file():
            destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            shutil.copytree(path.parent, destination, dirs_exist_ok=True)
        relative = destination.relative_to(work_directory).as_posix()
        message = "Integrate preserved local runtime repairs with the installed update"
        result.append({"family": "runtime-update-" + path.parent.name, "state": "held", "tables": 0,
            "priority": 0, "message": message, "failure_signature": message,
            "original_jobs": [], "count_scope": "preserved local code changes, not conversion failures",
            "repair_receipt": "work/" + relative + "/receipt.json",
            "files": [entry["path"] for entry in pending],
            "instructions": "Compare the saved base/local/incoming files and patch with current repository code. "
                            "Integrate useful repairs or document that the published implementation supersedes them. "
                            "Keep all saved evidence. Do not redo collection or change the run or spending ledger."})
    return result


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
        run_git(repository, "merge-base", "--is-ancestor", "HEAD", "origin/main", environment=environment)
        preserve_generated_reports(repository, environment=environment)
        saved_repairs = preserve_local_code_repairs(repository, state_directory, environment=environment)
        try:
            run_git(repository, "merge", "--ff-only", "--no-autostash", "origin/main", environment=environment)
        except BaseException:
            # Restore the preserved edits against the unchanged checkout when
            # an unrelated owner input or Git failure prevents installation.
            reconcile_local_code_repairs(repository, saved_repairs)
            raise
        reconcile_local_code_repairs(repository, saved_repairs)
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
