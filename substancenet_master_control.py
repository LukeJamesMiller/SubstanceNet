#!/usr/bin/env python3
"""Operate the SubstanceNet master through owner commands.

Budget, worker and reporting commands save requests without starting work or
resetting spending. Starting or resuming work is an explicit separate command.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fcntl
import importlib
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time

from substancenet_master_controls import (
    BUDGET_EPOCH, CONTROL_FIELDS, parse_markdown_controls, resolve_controls,
    update_local_controls,
)
from substancenet_master_reporting import render_terminal
from substancenet_master_resume_parallel import resume_task_arguments


def argument_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.home() / "SubstanceNet")
    parser.add_argument("--runtime", type=Path, default=Path.home() / "substancenet-runtime")
    commands = parser.add_subparsers(dest="command")
    status = commands.add_parser("status", help="Read the checkpoint, spending and current supervisor lock.")
    status.add_argument("--json", action="store_true", help="Return structured status.")
    status.add_argument("--watch", type=float, nargs="?", const=10, metavar="SECONDS",
                        help="Repeat the read-only status; default interval 10 seconds.")
    budget = commands.add_parser("budget", help="Show or set total run/project caps; never resets spending or starts work.")
    budget.add_argument("--run", type=float, dest="run_budget", metavar="USD", help="Total allowance for the current run, including prior charges.")
    budget.add_argument("--project", type=float, dest="project_budget", metavar="USD", help="Total master-epoch allowance, including prior runs.")
    workers = commands.add_parser("workers", help="Request conversion workers within the owner ceiling.")
    workers.add_argument("count", type=int, metavar="COUNT")
    workers.add_argument("--max", type=int, dest="ceiling", metavar="COUNT", help="Also change the owner worker ceiling.")
    reporting = commands.add_parser("reporting", help="Set terminal and GitHub reporting intervals.")
    reporting.add_argument("--shell-seconds", type=float)
    reporting.add_argument("--github-seconds", type=float)
    commands.add_parser("pause", help="Pause admission and model work at the next control poll.")
    commands.add_parser("stop", help="Request an orderly stop and retain outputs, journals and spending.")
    resume = commands.add_parser("resume", help="Resume an active paused master, or launch the same stopped run in the foreground.")
    resume.add_argument("--minutes", type=float, default=0, help="Optional elapsed cutoff for a stopped run being launched; 0 means none.")
    start = commands.add_parser("start", help="Launch in the foreground; retain the current run unless --new-run is explicit.")
    start.add_argument("--new-run", action="store_true", help="Explicitly allocate another run allowance; cumulative spending is retained.")
    start.add_argument("--minutes", type=float, default=0)
    controls = commands.add_parser("controls", help="Show requested controls, their source and the last applied settings.")
    controls.add_argument("--use-github", action="store_true", help="Clear local master settings and follow the current GitHub controls; does not start a process.")
    check = commands.add_parser("check", help="Check runtime configuration without a model call; run while the supervisor is stopped.")
    check.add_argument("--json", action="store_true")
    update = commands.add_parser("update", help="Stop safely, install the latest code, and leave stopped.")
    update.add_argument("--resume", action="store_true", help="After installation, resume the same run in the foreground.")
    instruction = commands.add_parser("instruct", help="Set the current local owner instruction; the master records its review/application.")
    instruction.add_argument("text", nargs="?")
    instruction.add_argument("--file", type=Path)
    answer = commands.add_parser("answer", help="Answer a question without editing a file.")
    answer.add_argument("identifier", metavar="Q-NNN")
    answer.add_argument("text", nargs="?")
    answer.add_argument("--file", type=Path)
    help_command = commands.add_parser("help", help="Show all commands, or help for one command.")
    help_command.add_argument("topic", nargs="?", choices=tuple(commands.choices))
    return parser, commands.choices


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def git_read(repository, *arguments):
    environment = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    result = subprocess.run(["git", "-C", str(repository), *arguments], env=environment,
                            capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise RuntimeError("Cannot read the checkout's cached GitHub controls. Install the update before using this command.")
    return result.stdout.strip()


def repository_state_directory(repository, runtime):
    """Use the installed runtime's exact repository identity and state mapping."""
    sys.path.insert(0, str(runtime))
    try:
        state = importlib.import_module("substancenet_execution_state")
    except ImportError as error:
        raise RuntimeError("The installed SubstanceNet runtime is unavailable at " + str(runtime) + ".") from error
    identity = state.canonical_repository_identity(git_read(repository, "remote", "get-url", "origin"))
    return Path(state.state_path(identity)).expanduser().resolve()


def read_document(path):
    path = Path(path)
    if path.is_symlink():
        raise ValueError(path.name + " must be an ordinary file.")
    if not path.exists():
        return {}
    if not path.is_file():
        raise ValueError(path.name + " must be an ordinary file.")
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(path.name + " must contain an object.")
    return document


def configuration_sources(repository):
    defaults = json.loads(git_read(repository, "show", "origin/main:master_controls.json"))
    remote = parse_markdown_controls(git_read(repository, "show", "origin/main:OVERRIDES.md"))
    return defaults, remote


def requested_controls(repository, state_directory):
    defaults, remote = configuration_sources(repository)
    return resolve_controls(defaults, remote, state_directory)


def supervisor_state(state_directory):
    """Probe an existing shared lock without creating or changing a file."""
    path = state_directory / "supervisor.lock"
    if path.is_symlink():
        raise ValueError("The supervisor lock must be an ordinary file.")
    held = False
    if path.exists():
        if not path.is_file():
            raise ValueError("The supervisor lock must be an ordinary file.")
        with path.open("rb") as stream:
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                held = True
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
    active = read_document(state_directory / "execution" / "active.json") if held else {}
    return {"lock_held": held, "master_active": held and active.get("phase") == "parquet_master",
            "recorded_phase": active.get("phase"), "recorded_pid": active.get("pid"),
            "recorded_run_id": active.get("run_id"),
            "stop_requested": (state_directory / "parquet-master" / "stop.json").exists()}


def collect_status(repository, state_directory):
    receipt = read_document(state_directory / "parquet-master" / "latest.json")
    document = {**receipt, "observed_utc": utc_now(), "process": supervisor_state(state_directory)}
    if not receipt:
        document.update(state="not_started", budget_epoch=BUDGET_EPOCH)
    elif receipt.get("budget_epoch") not in {None, BUDGET_EPOCH}:
        raise ValueError("The saved master receipt belongs to a different spending epoch.")
    try:
        document["requested_owner_controls"] = requested_controls(repository, state_directory)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        document["owner_controls_error"] = str(error)
    requested = document.get("requested_owner_controls", {})
    applied = receipt.get("master_owner_controls", {})
    document["owner_control_application"] = (
        "applied" if requested.get("revision") and requested["revision"] == applied.get("revision")
        else "pending" if requested else "unavailable")
    if document["process"]["master_active"] and receipt.get("owner_control_interface_version", 0) < 1:
        document["owner_control_runtime_issue"] = (
            "The active supervisor has not loaded the command interface. "
            "Run 'substancenet update' before resuming; stop requests still work.")
    if receipt.get("run_id"):
        from substancenet_master import read_epoch_totals
        settings = receipt.get("settings", {})
        try:
            totals = read_epoch_totals(
                state_directory / "parquet-master" / "accounting" / BUDGET_EPOCH / "spending.sqlite3",
                receipt["run_id"], settings.get("budget_usd", 30), settings.get("project_budget_usd", 200))
            if totals is not None:
                document["spending"] = totals
        except (OSError, ValueError, sqlite3.Error) as error:
            document["spending_read_issue"] = type(error).__name__ + ": " + str(error)
    return document


def process_summary(process):
    if not process["lock_held"]:
        return "Supervisor: not running (shared lock is free)."
    if process["master_active"]:
        return "Supervisor: master lock held; recorded PID " + str(process.get("recorded_pid", "unknown")) + "."
    return "Supervisor: another workflow holds the shared lock (" + str(process.get("recorded_phase") or "unidentified") + ")."


CONTROL_LABELS = (
    ("action", "Action"), ("budget_usd", "Run budget USD"),
    ("project_budget_usd", "Project budget USD"), ("requested_workers", "Requested workers"),
    ("max_workers", "Worker ceiling"), ("shell_seconds", "Terminal interval seconds"),
    ("github_seconds", "GitHub interval seconds"), ("max_model_calls", "Model-call limit"),
)


def control_value(name, value):
    if value is None:
        return "automatic" if name == "requested_workers" else "unlimited" if name == "max_model_calls" else "unspecified"
    return format(value, "g") if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)


def render_controls(status, *, only=None):
    requested = status.get("requested_owner_controls", {})
    controls, sources = requested.get("controls", {}), requested.get("sources", {})
    applied = status.get("master_owner_controls", {})
    settings = applied.get("effective_settings", status.get("settings", {}))
    lines = ["Owner controls: " + status.get("owner_control_application", "unavailable") +
             "; GitHub values are from the last local fetch."]
    for name, label in CONTROL_LABELS:
        if name not in controls or only and name not in only:
            continue
        source = {"local": "local command", "github": "OVERRIDES.md",
                  "compatibility": "repository default"}.get(sources.get(name), sources.get(name, "unknown"))
        value = control_value(name, controls[name])
        prior = settings.get(name, applied.get("controls", {}).get(name))
        suffix = ""
        if status.get("owner_control_application") == "applied":
            if name in settings and settings[name] != controls[name]:
                suffix = "; effective this run " + control_value(name, settings[name])
        else:
            suffix = "; last applied " + control_value(name, prior) if name in settings or name in applied.get("controls", {}) else "; not yet applied"
        lines.append(f"{label}: {value} ({source}{suffix})")
    if requested.get("local_fields"):
        lines.append("Local settings override GitHub until 'substancenet controls --use-github'.")
    for name in ("owner_controls_error", "owner_control_runtime_issue"):
        if status.get(name):
            lines.append(status[name])
    return "\n".join(lines)


def display_status(status, *, as_json=False):
    if as_json:
        print(json.dumps(status, indent=2))
        return
    print(process_summary(status["process"]))
    if status.get("state") == "not_started":
        print("MASTER not started | No master execution is recorded.")
    else:
        print(render_terminal(status, status.get("expected_census_counts")))
    if status["process"].get("stop_requested"):
        print("Stop request: recorded; a held supervisor lock means shutdown is still in progress.")
    print(render_controls(status))
    if status.get("spending_read_issue"):
        print("Spending read issue: " + status["spending_read_issue"])


def request_changes(repository, state_directory, updates=None, *, clear_fields=()):
    defaults, remote = configuration_sources(repository)
    return update_local_controls(state_directory, updates, clear_fields=clear_fields,
                                 defaults=defaults, remote_settings=remote)


def describe_request(repository, state_directory, message):
    print(message)
    status = collect_status(repository, state_directory)
    print(process_summary(status["process"]))
    print(render_controls(status))
    if not status["process"]["master_active"]:
        print("No process was started. Use 'substancenet resume' to continue the saved run.")


def write_stop_request(state_directory):
    directory = state_directory / "parquet-master"
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / "stop.json"
    if path.is_symlink():
        raise ValueError("The stop request must be an ordinary file.")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=directory,
                                         prefix=".owner-stop-", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump({"requested_utc": utc_now(), "source": "owner_command"}, stream)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def execute_python(script, arguments):
    command = [sys.executable, str(script), *arguments]
    os.execv(sys.executable, command)
    return 0


def launch_master(args, repository, runtime, state_directory):
    process = supervisor_state(state_directory)
    if process["lock_held"]:
        if args.command != "resume" or not process["master_active"]:
            raise RuntimeError("A supervisor already holds the shared lock. Use status; no second process was started.")
        if process["stop_requested"]:
            raise RuntimeError("The master is still stopping. Wait for status to show 'not running', then run resume again. The stop request was retained.")
        if args.minutes:
            raise ValueError("--minutes applies when launching a stopped process. The active process was not changed.")
        request_changes(repository, state_directory, {"action": "run"})
        describe_request(repository, state_directory, "Resume requested for the existing supervisor.")
        return 0
    receipt = read_document(state_directory / "parquet-master" / "latest.json")
    if args.command == "resume" and not receipt:
        raise RuntimeError("No saved master run exists. Use 'substancenet start' for the first launch.")
    task_arguments = resume_task_arguments(state_directory)
    request_changes(repository, state_directory, {"action": "run"})
    command = ["--repo", str(repository), "--runtime", str(runtime), *task_arguments]
    if getattr(args, "new_run", False):
        command.append("--new-run")
    if args.minutes:
        command += ["--minutes", str(args.minutes)]
    print("Starting a new run allowance; cumulative master spending is retained." if getattr(args, "new_run", False)
          else "Resuming the saved run and remaining allowance." if receipt else "Starting the master with the current owner limits.", flush=True)
    return execute_python(repository / "substancenet_master.py", command)


def owner_text(args):
    if args.text is not None and args.file is not None:
        raise ValueError("Supply text or --file, not both.")
    if args.file is not None:
        return args.file.expanduser().read_text(encoding="utf-8")
    if args.text is None:
        raise ValueError("Supply instruction/answer text or --file.")
    return args.text


def main(argv=None):
    parser, commands = argument_parser()
    args = parser.parse_args(argv)
    if args.command in {None, "help"}:
        (commands[args.topic] if getattr(args, "topic", None) else parser).print_help()
        return 0
    if getattr(args, "watch", None) is not None and (not math.isfinite(args.watch) or args.watch <= 0):
        parser.error("--watch must be a positive finite interval.")
    if hasattr(args, "minutes") and (not math.isfinite(args.minutes) or args.minutes < 0):
        parser.error("--minutes must be finite and nonnegative.")
    repository = args.repo.expanduser().resolve()
    runtime = args.runtime.expanduser().resolve()
    try:
        # Update delegates exact-task recovery, authentication and the shared
        # lock to the existing updater. The default path never starts work.
        if args.command == "update":
            arguments = ["--repo", str(repository), "--runtime", str(runtime), "--update-only"]
            if not args.resume:
                return execute_python(repository / "substancenet_master_resume_parallel.py", arguments)
            result = subprocess.run([sys.executable, str(repository / "substancenet_master_resume_parallel.py"), *arguments])
            if result.returncode:
                return result.returncode
            return execute_python(repository / "substancenet_master_control.py",
                                  ["--repo", str(repository), "--runtime", str(runtime), "resume"])
        state_directory = repository_state_directory(repository, runtime)
        if args.command == "status":
            while True:
                display_status(collect_status(repository, state_directory), as_json=args.json)
                if args.watch is None:
                    return 0
                print(flush=True)
                time.sleep(args.watch)
        if args.command == "controls":
            if args.use_github:
                request_changes(repository, state_directory, clear_fields=CONTROL_FIELDS)
                print("Local master settings cleared. Current GitHub controls will apply at the next poll; no process was started.")
            status = collect_status(repository, state_directory)
            print(process_summary(status["process"]))
            print(render_controls(status))
            return 0
        if args.command == "budget":
            updates = {name: value for name, value in (("budget_usd", args.run_budget),
                       ("project_budget_usd", args.project_budget)) if value is not None}
            if updates:
                request_changes(repository, state_directory, updates)
                describe_request(repository, state_directory, "Budget limits requested. These are total caps; charges and reservations are unchanged.")
            else:
                status = collect_status(repository, state_directory)
                print(render_controls(status, only={"budget_usd", "project_budget_usd"}))
                spending = status.get("spending", {})
                if spending:
                    print("Charged USD: " + str(spending.get("run_usd", "unknown")) + " this run; " +
                          str(spending.get("project_usd", "unknown")) + " across the master epoch.")
            return 0
        if args.command == "workers":
            updates = {"requested_workers": args.count}
            if args.ceiling is not None:
                updates["max_workers"] = args.ceiling
            request_changes(repository, state_directory, updates)
            describe_request(repository, state_directory, "Worker target requested. Actual admission remains subject to measured resources.")
            return 0
        if args.command == "reporting":
            updates = {name: value for name, value in (("shell_seconds", args.shell_seconds),
                       ("github_seconds", args.github_seconds)) if value is not None}
            if not updates:
                raise ValueError("Supply --shell-seconds or --github-seconds.")
            request_changes(repository, state_directory, updates)
            describe_request(repository, state_directory, "Reporting intervals requested.")
            return 0
        if args.command == "pause":
            request_changes(repository, state_directory, {"action": "pause"})
            describe_request(repository, state_directory, "Pause requested. Active work reaches its normal interruption point before admission stops.")
            return 0
        if args.command == "stop":
            write_stop_request(state_directory)
            try:
                update_local_controls(state_directory, {"action": "stop"})
            except (OSError, ValueError) as error:
                print("Stop marker saved; the persistent action could not be saved: " + str(error), file=sys.stderr)
            print("Stop requested. Completed outputs, journals, charges and reservations are retained.")
            print(process_summary(supervisor_state(state_directory)))
            return 0
        if args.command in {"start", "resume"}:
            return launch_master(args, repository, runtime, state_directory)
        if args.command == "check":
            arguments = ["--repo", str(repository), "--runtime", str(runtime), "--check"]
            if args.json:
                arguments.append("--json")
            return execute_python(repository / "substancenet_master.py", arguments)
        if args.command in {"instruct", "answer"}:
            value = owner_text(args)
            sys.path.insert(0, str(runtime))
            legacy_controls = importlib.import_module("substancenet_census_controls")
            if args.command == "instruct":
                legacy_controls.update_local_controls(state_directory, instructions=value)
                print("Current local instruction saved. The master will record its review and application.")
            else:
                legacy_controls.update_local_controls(state_directory, answer=(args.identifier, value))
                print("Answer saved for " + args.identifier + ". The master will record its review and application.")
            return 0
        parser.error("Unknown command.")
    except KeyboardInterrupt:
        return 130
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print("SubstanceNet: " + str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
