#!/usr/bin/env python3
"""Execute SubstanceNet work with resource-aware worker allocation.

Collection, waiting, checkpoints, publication and status are deterministic.
Bounded model calls can implement repairs and recommend an automatic worker count.
"""
from __future__ import annotations

import argparse
import ast
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import uuid

from substancenet_execution_publication import GitPublication
from substancenet_execution_progress import counts as collection_counts, outstanding_followup, refresh_progress
from substancenet_execution_repairs import RepairPolicy
from substancenet_execution_state import VERSION, EventLog, atomic_json, canonical_repository_identity, read_spending, redact, state_path, utc_now
from substancenet_workflows import STATUS_STATE_PRIORITY, WorkflowExecutor, task_status_detail, validate_plan


ROOT = Path(__file__).resolve().parent
STATUS_BEGIN = "<!-- substancenet-execution:start -->"
STATUS_END = "<!-- substancenet-execution:end -->"


def worker_argument(value):
    if value == "auto":
        return value
    try:
        workers = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("--workers must be auto or an integer from 1 to 16.") from error
    if not 1 <= workers <= 16:
        raise argparse.ArgumentTypeError("--workers must be auto or an integer from 1 to 16.")
    return workers


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo", required=True, type=Path)
    result.add_argument("--production-root", type=Path, default=Path("/mnt/substancenet_data"))
    result.add_argument("--snapshot", default="first-2025-12")
    result.add_argument("--minutes", type=float, default=360)
    result.add_argument("--workers", type=worker_argument, default="auto", help="auto sizes concurrency from capacity and coordinator advice; an integer sets a manual ceiling.")
    result.add_argument("--max-workers", type=int, default=8, help="Maximum concurrent commands in auto mode (1–16).")
    result.add_argument("--budget-usd", type=float, default=10, help="Shared implementation, repair and worker-coordination allowance; 0 disables model use.")
    result.add_argument("--project-budget-usd", type=float, default=650, help="Existing cumulative model spending cap; the ledger is retained.")
    result.add_argument("--max-model-calls", type=int, default=40)
    result.add_argument("--reasoning-effort", choices=["low", "medium", "high"], default="low")
    result.add_argument("--reserve-gb", type=float, default=5)
    result.add_argument("--task", help="One additional bounded implementation instruction.")
    result.add_argument("--plan", action="append", type=Path, help="Additional executable JSON plan; can be repeated.")
    result.add_argument("--plan-only", action="store_true", help="Prepare/validate the queue without Git writes, model calls or execution.")
    result.add_argument("--status", action="store_true", help="Read local execution status and cumulative spending.")
    result.add_argument("--stop", action="store_true", help="Request a graceful stop of the new execution runtime.")
    result.add_argument("--retry-failed", action="store_true", help="Explicitly retry failed deterministic commands; interrupted nonresumable jobs stay held.")
    result.add_argument("--retry-development", action="store_true", help="Explicitly permit another attempt at a previously attempted development packet.")
    result.add_argument("--no-development", action="store_true", help="Run established workflows only, with zero model calls.")
    result.add_argument("--no-git-push", "--no-publish", dest="no_publish", action="store_true", help="Disable Git pushes only. Collector Release uploads remain enabled; use --plan-only to execute nothing.")
    result.add_argument("--publish-every", type=int, default=10, help="Batch this many successful checkpoints into one push; final progress is always flushed.")
    result.add_argument("--resume-incomplete", action="store_true", help="Accepted for compatibility; receipts always support resume.")
    result.add_argument("--console-format", choices=["human", "json"], default="human")
    return result


def repository_identity(repository):
    command = subprocess.run(["git", "-C", str(repository), "remote", "get-url", "origin"],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=15)
    if command.returncode:
        raise ValueError("--repo must name the existing SubstanceNet Git checkout.")
    return canonical_repository_identity(command.stdout.strip())


def combine_plans(plans, snapshot):
    """Stable namespaces preserve receipts as source queues evolve."""
    result = {"version": 1, "id": "substancenet-" + snapshot, "description": "Approved collection and construction workflows",
              "tasks": [], "gaps": [], "publication_paths": {}}
    used = set()
    resolved_gaps = set()
    for plan in plans:
        if not plan.get("tasks"):
            result["gaps"].extend(plan.get("gaps", []))
            continue
        validate_plan(plan)
        resolved = plan.get("resolves_gaps", [])
        if not isinstance(resolved, list) or any(not isinstance(item, str) or not item for item in resolved):
            raise ValueError("resolves_gaps must list explicit gap ids.")
        resolved_gaps.update(resolved)
        namespace = plan["id"]
        if namespace in used:
            raise ValueError("Two workflow plans use the same id: " + namespace)
        used.add(namespace)
        rename = {}
        for task in plan["tasks"]:
            full_name = namespace + "--" + task["id"]
            rename[task["id"]] = full_name if len(full_name) <= 120 else full_name[:100] + "--" + hashlib.sha256(full_name.encode()).hexdigest()[:16]
        for original in plan["tasks"]:
            task = dict(original)
            task["id"] = rename[original["id"]]
            task["dependencies"] = [rename[name] for name in task.get("dependencies", [])]
            for field in ("argv", "outputs"):
                if field in task:
                    task[field] = [value.replace("{plan_work}", "{plan_work}/" + namespace) for value in task[field]]
            if "cwd" in task:
                task["cwd"] = task["cwd"].replace("{plan_work}", "{plan_work}/" + namespace)
            result["tasks"].append(task)
            paths = plan.get("publication_paths", {}).get(original["id"], [])
            if paths:
                result["publication_paths"][task["id"]] = paths
        result["gaps"].extend(plan.get("gaps", []))
    result["gaps"] = [gap for gap in result["gaps"] if not isinstance(gap, dict) or gap.get("id") not in resolved_gaps]
    if result["tasks"]:
        validate_plan(result)
    return result


def committed_document(repository, path):
    """Load only a committed, unchanged local execution control file."""
    try:
        relative = path.resolve().relative_to(repository.resolve()).as_posix()
    except ValueError:
        return None, "The automatically discovered path resolves outside the repository."
    result = subprocess.run(["git", "-C", str(repository), "show", "HEAD:" + relative],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    if result.returncode or not path.is_file() or result.stdout != path.read_bytes():
        return None, "Not loaded: the file is uncommitted or differs from its committed version. Complete development and commit it, or explicitly supply a plan with --plan."
    try:
        document = json.loads(result.stdout)
    except (ValueError, UnicodeError) as error:
        return None, "The committed execution file is invalid JSON: " + str(error)
    return document, None


def apply_task_overrides(plan, document):
    """Repair builtin argv without changing stable identities or dependencies."""
    if not isinstance(document, dict) or document.get("version") != 1 or not isinstance(document.get("tasks"), dict):
        raise ValueError("Task overrides need version 1 and a tasks mapping.")
    replacements = document["tasks"]
    for identifier, changes in replacements.items():
        if not isinstance(identifier, str) or not isinstance(changes, dict) or not changes:
            raise ValueError("Task override entries must map task ids to changed command fields.")
        if set(changes) - {"argv", "revision", "timeout_seconds"}:
            raise ValueError("Task overrides may change only argv, revision and timeout_seconds.")
        if not isinstance(changes.get("revision"), str) or not changes["revision"]:
            raise ValueError("Each task override needs an explicit revision.")
    updated = dict(plan)
    updated["tasks"] = [dict(task, **replacements.get(task["id"], {})) for task in plan["tasks"]]
    if updated["tasks"]:
        validate_plan(updated)
    return updated


def load_plans(arguments, repository, work_root):
    from substancenet_recipes import build_plan
    base_plan = build_plan(repository, work_root, ROOT, snapshot=arguments.snapshot)
    plans = [{**base_plan, "gaps": list(base_plan.get("gaps", []))}]
    plans[0].setdefault("gaps", []).extend(outstanding_followup(repository))
    explicit = {path.expanduser().resolve() for path in (arguments.plan or [])}
    paths = set((repository / "execution" / "plans").glob("*.json")) | explicit
    for path in sorted(paths):
        if path.resolve() in explicit:
            document = json.loads(path.read_text())
        else:
            document, reason = committed_document(repository, path)
            if reason:
                plans[0]["gaps"].append({"id": "unready-plan-" + path.stem, "kind": "implementation", "path": str(path.relative_to(repository)), "reason": reason})
                continue
        if not isinstance(document, dict):
            raise ValueError("A workflow plan must be a JSON object: " + str(path))
        document.setdefault("gaps", [])
        if path.resolve() not in explicit:
            try:
                validate_plan(document)
                if any(item.get("id") == document["id"] for item in plans):
                    raise ValueError("The plan id duplicates another loaded workflow.")
                resolved = document.get("resolves_gaps", [])
                if not isinstance(resolved, list) or any(not isinstance(item, str) or not item for item in resolved):
                    raise ValueError("resolves_gaps must list explicit gap ids.")
            except ValueError as error:
                plans[0]["gaps"].append({"id": "invalid-plan-" + path.stem, "kind": "implementation", "path": str(path.relative_to(repository)), "reason": str(error)})
                continue
        plans.append(document)
    combined = combine_plans(plans, arguments.snapshot)
    overrides_path = repository / "execution/task_overrides.json"
    if overrides_path.exists():
        overrides, reason = committed_document(repository, overrides_path)
        if reason:
            combined["gaps"].append({"id": "unready-task-overrides", "kind": "implementation", "path": "execution/task_overrides.json", "reason": reason})
        else:
            try:
                combined = apply_task_overrides(combined, overrides)
            except ValueError as error:
                combined["gaps"].append({"id": "invalid-task-overrides", "kind": "implementation", "path": "execution/task_overrides.json", "reason": str(error)})
    return combined


def fcc_partition_seed_plan(plan):
    """Select small FCC planning jobs without starting observation downloads.

    The two phases share task IDs and the workflow receipt directory. The
    executor preserves receipts for tasks absent from this temporary view.
    A failed seed is retained in the full DAG and blocks only its edition.
    """
    tasks = []
    for task in plan.get("tasks", []):
        arguments = task.get("argv", [])
        if any(Path(argument).name == "fcc_paged_pipeline.py" and arguments[index + 1] == "seed"
               for index, argument in enumerate(arguments[:-1])):
            tasks.append(task)
    return {**plan, "tasks": tasks, "publication_paths": {}, "gaps": []}


def merge_repaired_plan(current, reloaded):
    """Adopt committed corrections without replacing active or finished work."""
    if current.get("id") != reloaded.get("id"):
        raise ValueError("A repair cannot replace the execution plan identity.")
    candidates = {task["id"]: task for task in reloaded["tasks"]}
    states = current.get("execution_states", {})
    repaired, changed = [], []
    for task in current["tasks"]:
        updated = dict(task)
        candidate = candidates.get(task["id"])
        if candidate and states.get(task["id"]) in {"failed", "pending", "blocked"}:
            for key in ("argv", "revision", "timeout_seconds"):
                if key in candidate:
                    updated[key] = candidate[key]
            if updated != task:
                changed.append(task["id"])
        repaired.append(updated)
    if not changed:
        return None
    result = {key: value for key, value in current.items() if key != "execution_states"}
    result["tasks"] = repaired
    validate_plan(result)
    return result


def owner_instructions(repository):
    path = repository / "OVERRIDES.md"
    return path.read_text() if path.exists() else "No local OVERRIDES.md found. Follow the explicitly provided owner task."


def development_context(repository, plan, work_root):
    runtime_notes = repository / "RUNTIME_NOTES.md"
    return {
        "runtime_notes": runtime_notes.read_text()[:12000] if runtime_notes.exists() else "",
        "remaining_workflows": plan.get("gaps", []),
        "already_scheduled": sorted({task["description"] for task in plan["tasks"]})[:100],
        "production_work_root": str(work_root),
        "plan_schema": {
            "version": 1, "id": "unique-short-name", "tasks": [{"id": "stable-name", "description": "Concrete operation",
                "argv": ["{python}", "{repo}/collectors/your_script.py", "--output", "{work}/receipt.json"],
                "cwd": "workspace", "dependencies": [], "resources": ["source:NN"], "writes_checkout": False,
                "timeout_seconds": 7200, "resumable": True, "outputs": ["{work}/receipt.json"], "revision": "1"}],
            "publication_paths": {"integration-task-id": ["collectors/your_script.py", "collection_records/source"]},
            "resolves_gaps": ["id of the implementation gap this plan schedules"]},
        "plan_contract": "Use exact interfaces read from existing code. Private acquisition/processing and short serialized integration are separate tasks. Same plan ids and task ids resume. Use {plan_work} for shared batch outputs. Set resumable true only for commands that reconcile existing side effects. Metadata publication_paths identifies exact repository paths for each successful integration; never include owner control files. Do not duplicate existing scheduled workflows. No source collection or large validation during development. Put native observation coverage and scientific limitations into the plan/adapter outputs. Do not label collection complete merely because a queue is empty.",
    }


def class_context(repository):
    specification = repository / "protocols" / "dataset_specification.md"
    text = specification.read_text() if specification.exists() else ""
    start = text.find("## 5. Class")
    end = text.find("## 6. Exploration")
    return text[start:end] if start >= 0 else "Implement the SubstanceNet snapshot interface with explicit construction parameters."


def construction_handoff_valid(repository):
    """A note alone cannot stand in for the requested dataset implementation."""
    path = repository / "execution" / "construction-handoff.json"
    try:
        handoff = json.loads(path.read_text())
        paths = handoff.get("implementation_paths", [])
        if not isinstance(paths, list) or not paths or not handoff.get("tests"):
            return False
        for name in paths:
            relative = Path(name)
            if relative.is_absolute() or ".." in relative.parts or relative.suffix != ".py":
                continue
            source = (repository / relative).resolve()
            if not source.is_relative_to(repository) or not source.is_file():
                continue
            tree = ast.parse(source.read_text())
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef) and node.name == "SubstanceNet":
                    methods = [item for item in node.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))]
                    if any(any(not isinstance(statement, (ast.Pass, ast.Expr)) for statement in method.body) for method in methods):
                        return True
    except (OSError, ValueError, TypeError, SyntaxError):
        pass
    return False


def coordination_message(coordination):
    message = (f"{coordination.get('state', 'available')}; "
               f"reviews {coordination.get('reviews', 0)}/{coordination.get('max_reviews', 12)}; "
               f"calls {coordination.get('model_calls', 0)}; "
               f"known cost ${coordination.get('cost_usd', 0):.4f}")
    if coordination.get("unresolved_requests"):
        message += f"; unresolved charges {coordination['unresolved_requests']}"
    if coordination.get("message"):
        message += "; " + str(coordination["message"])[:300]
    return redact(message)


def write_public_status(repository, summary, model_totals, development_results, gaps, publication_state):
    counts = summary.get("counts", {})
    lines = ["## Current execution", "", f"Updated (UTC): {utc_now()}",
             f"State: **{summary.get('state', 'not started')}**. Deterministic tasks: "
             f"{counts.get('succeeded', 0)} succeeded; {counts.get('running', 0)} running; {counts.get('pending', 0)} pending; {counts.get('failed', 0)} failed; "
             f"{counts.get('blocked', 0)} blocked; {counts.get('interrupted', 0)} interrupted.",
             "", "Collection commands, waiting and reporting use **0** model calls.",
             f"Total model estimate this run: **${model_totals.get('run_usd', 0):.4f}**. "
             f"Cumulative project estimate: **${model_totals.get('project_usd', 0):.4f}**.",
             f"Git publication: **{publication_state}**, observed before this report checkpoint.", "",
             "Task completion describes executable work, not whole-source coverage. See [collection progress](collection_records/PROGRESS.md) for source coverage.", ""]
    closeout_path = repository / "collection_records/execution/collection-closeout.json"
    if closeout_path.is_file():
        closeout = json.loads(closeout_path.read_text())
        lines += ["Collection: **" + ("closed" if closeout.get("collection_closed") else "incomplete") + "**. "
                  + "Remaining rows: " + (", ".join(map(str, closeout.get("remaining_rows", []))) or "none") + ".", ""]
    if summary.get("scheduler"):
        lines.extend(["Workers: " + WorkflowExecutor._scheduler_message(summary["scheduler"]) + ".", ""])
    if summary.get("coordination"):
        coordination = summary["coordination"]
        lines.extend(["Worker coordination: " + coordination_message(coordination) + ".", ""])
    pending = [record for record in summary.get("tasks", []) if record.get("state") != "succeeded"]
    pending.sort(key=lambda record: STATUS_STATE_PRIORITY.get(record.get("state"), 5))
    if pending:
        lines += ["### Remaining executable work", ""]
        for record in pending[:20]:
            lines.append(f"- **{record['id']}** ({record['state']}): {task_status_detail(record, redact)}")
        if len(pending) > 20:
            lines.append(f"- {len(pending) - 20} additional tasks are listed in the execution report.")
    if gaps:
        lines += ["", "### Coverage or implementation follow-up", ""]
        for gap in gaps[:20]:
            lines.append("- " + redact(json.dumps(gap, ensure_ascii=False) if not isinstance(gap, str) else gap)[:700])
    if development_results:
        lines += ["", "### Implementation work", ""]
        for result in development_results:
            lines.append("- " + redact(result.get("state", "unknown") + ": " + result.get("summary", ""))[:700])
    block = STATUS_BEGIN + "\n" + "\n".join(lines) + "\n" + STATUS_END
    path = repository / "STATUS.md"
    old = path.read_text() if path.exists() else "# SubstanceNet status\n"
    archives = []
    if STATUS_BEGIN in old and STATUS_END in old:
        start = old.index(STATUS_BEGIN)
        end = old.index(STATUS_END, start) + len(STATUS_END)
        new = old[:start] + block + old[end:]
    else:
        previous_path = Path("docs/history") / ("status-before-execution-" + hashlib.sha256(old.encode()).hexdigest()[:12] + ".md")
        archive = repository / previous_path
        archive.parent.mkdir(parents=True, exist_ok=True)
        if not archive.exists():
            archive.write_text(old)
        archives.append(str(previous_path))
        new = "# SubstanceNet status\n\n" + block + "\n\n## Earlier reports\n\n" + f"[Status before the execution update]({previous_path.as_posix()}). Detailed run records remain in `results/`.\n"
    tally = collection_counts(repository)
    collection_line = "Collection sources: " + "; ".join(f"{name}: {value}" for name, value in tally.items()) + "."
    new = new.replace("## Current execution\n", "## Current execution\n\n" + collection_line + "\n", 1)
    path.write_text(new)
    return archives


def execution_status(state_directory):
    """Read active receipts under the shared lock, without creating any state."""
    control = state_directory / "execution"
    active = {}
    held = False
    lock_path = state_directory / "supervisor.lock"
    if lock_path.exists():
        with lock_path.open("rb") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(lock, fcntl.LOCK_UN)
            except BlockingIOError:
                held = True
    active_path = control / "active.json"
    if held and active_path.exists():
        active = json.loads(active_path.read_text())
    latest_path = control / "latest.json"
    value = json.loads(latest_path.read_text()) if latest_path.exists() else {"state": "No execution run has been recorded."}
    if held:
        if active:
            value = {"state": "running", "run_id": active["run_id"], "active": active,
                     "summary": {"state": "running", "counts": {}, "tasks": []}}
            plan_id = active.get("plan_id")
            workflow_status = state_directory / "workflows" / str(plan_id) / "status.json"
            if plan_id and workflow_status.is_file() and workflow_status.stat().st_mtime >= active.get("started_epoch", float("inf")):
                value["summary"] = json.loads(workflow_status.read_text())
            activity = control / "activity.json"
            if activity.exists() and activity.stat().st_mtime >= active.get("started_epoch", float("inf")):
                value["activity"] = json.loads(activity.read_text())
        else:
            value["state"] = "A legacy or other supervisor holds the shared lock; no current execution-run record is available."
    value["spending"] = read_spending(state_directory, value.get("run_id"))
    publication_path = control / "publication.json"
    if publication_path.exists():
        value["publication"] = json.loads(publication_path.read_text())
    return value


def print_execution_status(value, json_console=False):
    if json_console:
        print(redact(json.dumps(value, indent=2)))
        return
    summary = value.get("summary", {})
    active = value.get("active", {})
    tally = summary.get("counts", {})
    spending = value.get("spending", {})
    activity = value.get("activity", {})
    state = value.get("state") or summary.get("state", "unknown")
    lines = ["State: " + str(state) + (" (" + active["phase"] + ")" if active.get("phase") else ""),
             "Run: " + str(value.get("run_id", "none")),
             "Activity: " + str(activity.get("description") or activity.get("message") or activity.get("event") or "none recorded")[:300],
             "Tasks: " + ("; ".join(f"{key}: {tally.get(key, 0)}" for key in ("succeeded", "running", "pending", "failed", "blocked", "interrupted")) if tally else "queue not started"),
             f"API estimate: run ${spending.get('run_usd', 0):.4f}; project ${spending.get('project_usd', 0):.4f}; unresolved requests {spending.get('pending_requests', 0)}",
             "Publication: " + str(value.get("publication", {}).get("state", "no checkpoint recorded")),
             "Updated (UTC): " + str(activity.get("time") or summary.get("updated_utc") or value.get("updated_utc") or active.get("started_utc", "unknown")),
             "Log: " + str(active.get("log_path", "execution run reports are in the runtime state directory"))]
    repair = active.get("repair", value.get("repair", {}))
    if repair:
        lines.insert(6, "Repairs: " + str(repair.get("state", "available")) +
                     f"; packets {repair.get('packets_started', 0)}/{repair.get('max_packets', 3)}" +
                     ("; " + str(repair["message"])[:220] if repair.get("message") else ""))
    scheduler = summary.get("scheduler", {})
    if isinstance(scheduler, dict) and {"workers", "running"}.issubset(scheduler):
        lines.insert(4, "Workers: " + WorkflowExecutor._scheduler_message(scheduler))
    coordination = summary.get("coordination", value.get("coordination", {}))
    if coordination:
        lines.insert(5, "Coordination: " + coordination_message(coordination))
    interesting = [record for record in summary.get("tasks", []) if record.get("state") in {"running", "failed", "blocked", "interrupted"}]
    interesting.sort(key=lambda item: STATUS_STATE_PRIORITY.get(item.get("state"), 5))
    visible = [item for index, item in enumerate(interesting)
               if index < 5 or item.get("state") in {"failed", "interrupted"}]
    for item in visible:
        identifier = redact(item["id"])
        description = redact(item.get("description") or item["id"])[:160]
        label = identifier + (": " + description if description != identifier else "")
        message_limit = 400 if item.get("state") in {"failed", "interrupted"} else 200
        lines.append(f"- {item['state']}: {label} — {task_status_detail(item, redact, message_limit)}")
    print(redact("\n".join(line.replace("\n", " ") for line in lines)))


def main(argv=None):
    arguments = parser().parse_args(argv)
    if any(not math.isfinite(value) or value <= 0 for value in (arguments.minutes, arguments.project_budget_usd, arguments.reserve_gb)):
        raise SystemExit("Time, project cap and disk reserve must be positive finite values.")
    if not math.isfinite(arguments.budget_usd) or arguments.budget_usd < 0 or not 1 <= arguments.max_workers <= 16 or not 0 <= arguments.max_model_calls <= 200 or not 1 <= arguments.publish_every <= 1000:
        raise SystemExit("Invalid run budget, worker count or model-call limit.")
    automatic_workers = arguments.workers == "auto"
    maximum_workers = arguments.max_workers if automatic_workers else arguments.workers
    os.umask(0o077)
    repository = arguments.repo.expanduser().resolve()
    identity = repository_identity(repository)
    state_directory = state_path(identity)
    control = state_directory / "execution"
    if arguments.status:
        print_execution_status(execution_status(state_directory), arguments.console_format == "json")
        return 0
    control.mkdir(parents=True, exist_ok=True, mode=0o700)
    if arguments.stop:
        atomic_json(control / "stop.json", {"requested_utc": utc_now()})
        print("Stop requested. The new execution runtime will stop active commands and preserve receipts. This command does not stop the legacy supervisor.")
        return 0
    lock = (state_directory / "supervisor.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        raise SystemExit("A supervisor is already running. Stop that run before launching this one.")
    run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-exec-" + uuid.uuid4().hex[:8]
    logger = EventLog(control / (run_id + ".jsonl"), arguments.console_format == "json")
    active_path = control / "active.json"
    active_record = {"run_id": run_id, "pid": os.getpid(), "started_utc": utc_now(), "started_epoch": time.time(),
                     "phase": "planning", "log_path": str(control / (run_id + ".jsonl"))}
    atomic_json(active_path, active_record)
    stop_event = threading.Event()
    deadline = time.monotonic() + arguments.minutes * 60
    publisher = GitPublication(repository, state_directory, logger, deadline, stop_event, enabled=not arguments.no_publish, publish_every=arguments.publish_every)
    worker = None
    coordinator = None
    repair_policy = None
    results = []
    summary = {"state": "not_started", "counts": {}, "tasks": []}
    plan = {"tasks": [], "gaps": []}
    error = None
    started = False
    reclaimable_packages = set()
    attempted_seed_failures = set()
    attempted_seed_holds = set()
    prior_handlers = {}
    stop_path = control / "stop.json"
    stop_path.unlink(missing_ok=True)
    for signum in (signal.SIGTERM, signal.SIGINT):
        prior_handlers[signum] = signal.signal(signum, lambda *_: stop_event.set())

    def monitor_stop():
        while not stop_event.wait(1):
            if stop_path.exists():
                stop_event.set()
                break

    threading.Thread(target=monitor_stop, daemon=True, name="execution-stop").start()
    try:
        storage = arguments.production_root.expanduser().resolve()
        if not storage.is_dir() or not os.path.ismount(storage) or not os.access(storage, os.W_OK | os.X_OK):
            raise RuntimeError("--production-root must be the mounted writable data volume.")
        from substancenet_worker_capacity import check_storage_capacity, probe_capacity
        initial_capacity = probe_capacity(repository, state_directory, storage)
        storage_check = check_storage_capacity(initial_capacity, int(arguments.reserve_gb * 1_000_000_000))
        space_readings = "; ".join("/".join(item.get("roles", [])) + ": "
                                   + (f"{item['free_bytes'] / 1e9:.2f} GB free" if item.get("free_bytes") is not None else "unavailable")
                                   for item in initial_capacity.get("filesystems", []))
        logger("storage_capacity", capacity=initial_capacity, message=storage_check["message"] + " " + space_readings)
        if not arguments.plan_only and not storage_check["allowed"]:
            raise RuntimeError(storage_check["message"])
        work_root = storage / "execution" / hashlib.sha256(identity.encode()).hexdigest()[:16]
        if not arguments.plan_only:
            work_root.mkdir(parents=True, exist_ok=True, mode=0o700)
            publisher.synchronize()
            started = True
        plan = load_plans(arguments, repository, work_root)
        active_record.update(plan_id=plan["id"], phase="planning" if arguments.plan_only else "development")
        atomic_json(active_path, active_record)
        atomic_json(control / "plan.json", plan)
        logger("execution_plan", message=f"{len(plan['tasks'])} executable tasks; {len(plan.get('gaps', []))} follow-up items. "
               + (f"Automatic workers; ceiling {maximum_workers}. Bounded coordination shares the model budget." if automatic_workers else
                  f"Manual worker ceiling {maximum_workers}; resource checks enabled."))
        if arguments.plan_only:
            print(redact(json.dumps({"plan": str(control / "plan.json"), "tasks": len(plan['tasks']), "gaps": plan.get('gaps', []), "model_calls": 0}, indent=2)))
            return 0

        from substancenet_execution_agent import DevelopmentWorker
        worker = DevelopmentWorker(repository, state_directory, run_id, identity, logger, deadline, stop_event,
                                   budget_usd=0 if arguments.no_development else arguments.budget_usd,
                                   project_budget_usd=arguments.project_budget_usd, max_calls=arguments.max_model_calls,
                                   effort=arguments.reasoning_effort)
        if automatic_workers:
            from substancenet_worker_coordination import WorkerCoordinator
            coordinator = WorkerCoordinator(worker, logger, maximum_workers)
        repair_policy = RepairPolicy(state_directory, run_id, logger,
                                     retry_development=arguments.retry_development)
        active_record["repair"] = {**repair_policy.summary(),
                                  "state": "disabled" if arguments.no_development or arguments.budget_usd == 0 or arguments.max_model_calls == 0 else "available"}
        atomic_json(active_path, active_record)
        instructions = owner_instructions(repository)

        def develop(identifier, task, context, calls):
            if arguments.no_development or arguments.budget_usd == 0 or stop_event.is_set():
                return None
            result = worker.develop(identifier, instructions + "\n\nCURRENT TASK:\n" + task, context,
                                    max_calls=calls, force=arguments.retry_development)
            results.append(result)
            if result.get("state") == "complete" and result.get("changed_paths") and not result.get("reused"):
                try:
                    publisher.checkpoint(result["changed_paths"], "implement " + identifier, force=True)
                except Exception as publication_error:
                    logger("implementation_publication_pending", reason=redact(publication_error))
            return result

        if arguments.task:
            develop("owner-task-" + hashlib.sha256(arguments.task.encode()).hexdigest()[:12], arguments.task,
                    development_context(repository, plan, work_root), 16)
        # One finite implementation packet, not a reasoning loop around each batch.
        actionable = [gap for gap in plan.get("gaps", []) if not isinstance(gap, dict) or gap.get("kind", "implementation") == "implementation"]
        if actionable:
            context = development_context(repository, plan, work_root)
            context["remaining_workflows"] = actionable
            develop("remaining-workflows", "Wire the remaining accessible work to deterministic executable plans. Prioritize existing private outputs, WONDER D77, and unfinished ACS editions. Do not repeat work already scheduled. Convert material technical gaps to specific failure records; close exhausted historical searches with documented limitations under the latest owner instructions. Write complete finite plans in execution/plans. Do not run collection now.", context, 24)
        # Construction is not held behind obsolete source-reconstruction gates.
        if not construction_handoff_valid(repository):
            construction = develop("construction-foundation", "Begin implementing the SubstanceNet dataset class against the actual available snapshot. Reuse any existing implementation. Implement a usable explicit-parameter county tabular path and graph interface with focused offline fixtures. Preserve source flags, units and temporal/geographic definitions; do not choose the owner's scientific defaults. Document unsupported adapters/options honestly. Do not perform exhaustive option exploration or read/reconstruct all source data. Record actual implementation paths, focused tests and remaining work in execution/construction-handoff.json using keys implementation_paths (a list of repository-relative Python files), tests, and remaining_work. At least one listed file must implement the SubstanceNet class. A handoff note alone is not an implementation; do not call the full class complete unless supported.",
                    {"class_requirements": class_context(repository), "runtime_notes": development_context(repository, plan, work_root)["runtime_notes"]}, 16)
            if construction and construction.get("state") == "complete" and not construction_handoff_valid(repository):
                construction["state"] = "partial"
                construction["summary"] += " The construction handoff does not identify a tested SubstanceNet implementation."
                if construction.get("receipt_path"):
                    receipt_path = Path(construction["receipt_path"])
                    receipt = json.loads(receipt_path.read_text())
                    receipt["result"] = construction
                    atomic_json(receipt_path, receipt)
        plan = load_plans(arguments, repository, work_root)
        seed_plan = fcc_partition_seed_plan(plan)
        if seed_plan["tasks"] and not stop_event.is_set():
            active_record.update(plan_id=plan["id"], phase="partition planning")
            atomic_json(active_path, active_record)
            atomic_json(control / "plan.json", seed_plan)
            logger("fcc_partition_planning", message=f"Preparing {len(seed_plan['tasks'])} FCC range plans; saved pages are reused.")
            seed_executor = WorkflowExecutor(repository, state_directory, work_root, logger, deadline, stop_event,
                                             workers=maximum_workers, reserve_bytes=int(arguments.reserve_gb * 1_000_000_000),
                                             retry_failed=arguments.retry_failed, capacity_checks=True,
                                             automatic_workers=automatic_workers)
            summary = seed_executor.run(seed_plan)
            attempted_seed_failures = {task["id"] for task in summary.get("tasks", [])
                                       if task.get("state") == "failed"}
            attempted_seed_holds = {task["id"] for task in summary.get("tasks", [])
                                    if task.get("state") != "succeeded"}
            plan = load_plans(arguments, repository, work_root)
            logger("fcc_partition_planned", message=f"Range plans prepared; {len(plan['tasks'])} tasks in the shared queue. "
                   f"{summary.get('counts', {}).get('failed', 0)} edition planning failures.")
        active_record.update(plan_id=plan["id"], phase="execution")
        atomic_json(active_path, active_record)
        atomic_json(control / "plan.json", plan)

        def reclaim_completed_packages(publication):
            if publication.get("state") != "published":
                return
            from adapters.source_pipeline import reclaim_package
            for candidate in list(reclaimable_packages):
                try:
                    reclaim_package(repository, Path(candidate), work_root, logger)
                    reclaimable_packages.discard(candidate)
                except Exception as cleanup_error:
                    logger("storage_cleanup_pending", reason=redact(cleanup_error))

        def successful_task(task, receipt):
            paths = plan.get("publication_paths", {}).get(task["id"], [])
            if not paths:
                return {"state": "private"}
            if not task.get("writes_checkout"):
                raise ValueError("A publishing task must declare writes_checkout=true.")
            publication = publisher.checkpoint(paths, task["description"])
            # Only successful, committed integrations enter this reclamation
            # set. Other active or failed workspaces are never swept.
            if publication.get("state") in {"published", "queued"} and publication.get("commit"):
                arguments_list = task.get("argv", [])
                if "--candidate" in arguments_list:
                    candidate = arguments_list[arguments_list.index("--candidate") + 1]
                    if "{" not in candidate:
                        reclaimable_packages.add(candidate)
            reclaim_completed_packages(publication)
            return publication

        def repair_failed_tasks(failures, current_plan):
            """One event-triggered packet while private tasks continue running."""
            nonlocal plan

            def report_repair(state=None, message=None):
                detail = repair_policy.summary()
                if state is not None:
                    detail["state"] = state
                if message is not None:
                    detail["message"] = message
                active_record["repair"] = detail
                atomic_json(active_path, active_record)

            def adopt(candidate):
                nonlocal plan
                revised = merge_repaired_plan(current_plan, candidate)
                if revised is not None:
                    plan = revised
                    atomic_json(control / "plan.json", plan)
                return revised

            def acknowledge(revised, handled_ids):
                # A packet can cover fewer causes than the current failure
                # cohort. Explicit acknowledgement leaves the other causes
                # eligible for the next bounded packet without a fresh error.
                return {**(revised if revised is not None else current_plan),
                        "repair_handled_task_ids": sorted(set(handled_ids))}

            # A correction committed during an earlier packet may also apply
            # to a task which was already running then and has since failed.
            # Loading that small control file is deterministic, not another
            # development request or a repeat inventory scan.
            overrides_path = repository / "execution/task_overrides.json"
            if overrides_path.exists():
                overrides, reason = committed_document(repository, overrides_path)
                if not reason:
                    try:
                        revised = adopt(apply_task_overrides(current_plan, overrides))
                    except (ValueError, TypeError, KeyError) as invalid_override:
                        logger("repair_override_held", message=redact(invalid_override))
                    else:
                        if revised is not None:
                            report_repair("applied", "Applied an existing committed correction without a model call.")
                            original = {task["id"]: task for task in current_plan["tasks"]}
                            changed = {task["id"] for task in revised["tasks"] if task != original[task["id"]]}
                            return acknowledge(revised, [item["id"] for item in failures if item["id"] in changed])
            if arguments.no_development or arguments.budget_usd == 0 or arguments.max_model_calls == 0:
                report_repair("disabled", "Model repairs disabled; independent executable work continues.")
                return None
            if stop_event.is_set() or time.monotonic() >= deadline:
                report_repair("stopped", "No repair started after the stop request or run deadline.")
                return None
            allowance = worker.totals()
            if allowance.get("api_blocked"):
                report_repair("blocked", str(allowance["api_blocked"]))
                return None
            if allowance.get("model_calls", 0) >= arguments.max_model_calls or allowance.get("remaining_usd", arguments.budget_usd) <= 0:
                report_repair("exhausted", "The shared model allowance is exhausted; independent work continues.")
                return None
            if not os.environ.get("OPENAI_API_KEY"):
                report_repair("unavailable", "OPENAI_API_KEY is unavailable; independent executable work continues.")
                return None
            packet = repair_policy.select(failures, current_plan)
            report_repair()
            if packet is None:
                return None
            active_record["phase"] = "repair"
            report_repair("repairing", "Repairing a grouped failure while private tasks continue.")
            logger("repair_started", description=packet["identifier"],
                   message="Bounded repair started; independent private commands continue; repository registration is paused.")
            try:
                context = {**packet["context"], "plan_path": str(control / "plan.json"),
                           "schema": development_context(repository, current_plan, work_root)["plan_schema"]}
                repair = develop(packet["identifier"],
                    "Repair the identified executable failure family using the local logs and relevant code. "
                    "Private source commands are running concurrently. Write NEW repository-local collector or wrapper files; "
                    "do not edit any existing entrypoint or helper that an active command can read. "
                    "Do not run production downloads, uploads or polling inside the model loop. Run a focused offline test. "
                    "Add or merge execution/task_overrides.json using {version:1,tasks:{FULL_NAMESPACED_TASK_ID:"
                    "{argv:[corrected command arguments],revision:new explicit revision,timeout_seconds:optional limit}}}. "
                    "Apply the tested correction to matching failed and unstarted sibling tasks when the same cause applies. "
                    "An override may also be recorded for an active sibling, but the runtime will defer its use until that "
                    "command finishes; never stop or replace active work. Preserve IDs, dependencies, outputs, resources, "
                    "scientific scope and all successful receipts. Do not create unrelated plans or cleanup work. "
                    "Only committed changed command definitions are eligible for retry. Unchanged failures remain held.",
                    context, 12)
                revised = None
                if repair and repair.get("state") == "complete":
                    revised = adopt(load_plans(arguments, repository, work_root))
                state = "repaired" if revised is not None else "unchanged" if repair and repair.get("state") == "complete" else (repair or {}).get("state", "unavailable")
                repair_policy.finish(packet, state, (repair or {}).get("summary", "No changed executable correction was accepted."))
                report_repair()
                logger("repair_finished", description=packet["identifier"],
                       message="Tested committed corrections queued; successful work is retained." if revised is not None else
                       "No executable correction accepted; unchanged failures remain held and independent work continues.")
                return acknowledge(revised, packet["handled_failure_ids"])
            except Exception as repair_error:
                repair_policy.finish(packet, "failed", redact(repair_error))
                report_repair()
                logger("repair_failed", message=redact(f"{type(repair_error).__name__}: {repair_error}"))
                return acknowledge(None, packet["handled_failure_ids"])
            finally:
                active_record["phase"] = "execution"
                atomic_json(active_path, active_record)

        if plan["tasks"]:
            executor = WorkflowExecutor(repository, state_directory, work_root, logger, deadline, stop_event,
                                        workers=maximum_workers, reserve_bytes=int(arguments.reserve_gb * 1_000_000_000),
                                        retry_failed=arguments.retry_failed, on_success=successful_task,
                                        on_failure=repair_failed_tasks, capacity_checks=True,
                                        automatic_workers=automatic_workers, worker_coordinator=coordinator,
                                        retry_failed_exclude=attempted_seed_failures,
                                        held_task_ids=attempted_seed_holds)
            summary = executor.run(plan)
            # A crash between computation and its callback can leave a success
            # receipt without a checkpoint. Retry publication, never processing.
            by_id = {task["id"]: task for task in plan["tasks"]}
            for record in summary["tasks"]:
                if record["state"] == "succeeded" and record.get("publication_pending") and not stop_event.is_set():
                    try:
                        result = successful_task(by_id[record["id"]], record)
                        record.update(executor.record_publication(record["id"], result))
                    except Exception as publication_error:
                        logger("publication_pending", reason=redact(publication_error))
        else:
            summary = {"state": "no_executable_work", "counts": {}, "tasks": []}
    except Exception as exception:
        error = redact(f"{type(exception).__name__}: {exception}")
        logger("execution_error", reason=error)
        summary["state"] = "failed"
        summary["error"] = error
    finally:
        active_record["phase"] = "reporting"
        atomic_json(active_path, active_record)
        if not arguments.plan_only:
            model_totals = worker.totals() if worker else {"run_usd": 0.0, **read_spending(state_directory)}
            report = {"version": VERSION, "run_id": run_id, "updated_utc": utc_now(), "summary": summary,
                      "model": model_totals, "development": results, "gaps": plan.get("gaps", []),
                      "collection_model_calls": 0, "error": error,
                      "routine_model_calls": model_totals.get("coordination_model_calls", 0),
                      "coordination": coordinator.summary() if coordinator else {},
                      "repair": active_record.get("repair", {})}
            atomic_json(control / "latest.json", report)
            atomic_json(control / (run_id + ".json"), report)
            if started:
                report_path = repository / "results" / (run_id + ".json")
                atomic_json(report_path, report)
                publication_result = publisher.push()
                publication = publication_result.get("state", "pending")
                if "reclaim_completed_packages" in locals():
                    reclaim_completed_packages(publication_result)
                progress_paths = []
                try:
                    progress_paths = refresh_progress(repository, arguments.snapshot, logger)
                except Exception as progress_error:
                    logger("collection_progress_error", reason=redact(progress_error))
                archive_paths = write_public_status(repository, summary, model_totals, results, plan.get("gaps", []), publication)
                try:
                    final_publication = publisher.checkpoint(["STATUS.md", str(report_path.relative_to(repository)), *archive_paths, *progress_paths], "record execution progress", force=True)
                    report["publication"] = final_publication if final_publication.get("state") != "unchanged" else publication_result
                    atomic_json(control / "latest.json", report)
                    atomic_json(control / (run_id + ".json"), report)
                except Exception as publication_error:
                    logger("publication_pending", reason=redact(publication_error))
            logger("execution_finished", message=f"{summary.get('state')}; collection model calls 0; total model spend ${model_totals.get('run_usd', 0):.4f}.",
                   coordination=coordinator.summary() if coordinator else {})
        if worker:
            worker.close()
        stop_event.set()
        for signum, handler in prior_handlers.items():
            signal.signal(signum, handler)
        active_path.unlink(missing_ok=True)
        lock.close()
    if stop_event.is_set() and summary.get("state") == "stopped":
        return 130
    return 1 if error or summary.get("state") in {"partial", "failed", "no_executable_work"} else 0


if __name__ == "__main__":
    raise SystemExit(main())
