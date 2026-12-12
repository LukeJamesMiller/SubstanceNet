#!/usr/bin/env python3
"""Finish the bounded collection queue and report to the shell and GitHub.

Uses the existing repository lock, original registrations and Release publisher.
Source failures are independent. Only verified registrations or explicit source
dispositions close a row; local errors never turn into an inaccessible-data claim.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import fcntl
import importlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
from types import SimpleNamespace
import uuid

from substancenet_execution_publication import GitPublication
from substancenet_execution_progress import exclusion_evidence_registered, read_progress, refresh_progress
from substancenet_execution_state import EventLog, atomic_json, read_spending, redact, state_path, utc_now
from substancenet_run import execution_status, print_execution_status, repository_identity, write_public_status
from adapters import source_pipeline as common

VERSION = "2026-12-collection-finish-1"
ROOT = Path(__file__).resolve().parent
RECORD_DIRECTORY = Path("collection_records/execution/completion-20261212")
DISPOSITIONS = RECORD_DIRECTORY / "dispositions.json"
TERMINAL = {"Complete", "Complete with limitations", "Excluded from first version"}
JOBS = (
    (27, "Integrate HRSA recovery evidence and resolve observation dates", "hrsa_collection_finish", "run"),
    (29, "Collect CMS QIES Q1 2025 from its identified API edition", "cms_qies_collection_finish", "run"),
    (37, "Collect the newly released 2025 Census income and poverty estimates", "native_collection_finish", "saipe"),
    (43, "Collect four missing HUD CHAS county editions", "native_collection_finish", "chas"),
    (56, "Reconcile LEHD published originals, county tables and actual year coverage", "lehd_collection_finish", "run"),
    (26, "Resolve historical NPPES through the bounded original-archive pass", "nppes_collection_finish", "run"),
)


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo", required=True, type=Path)
    result.add_argument("--production-root", type=Path, default=Path("/mnt/substancenet_data"))
    result.add_argument("--snapshot", default="first-2025-12")
    result.add_argument("--workers", type=int, choices=(1, 2), default=2)
    result.add_argument("--reserve-gb", type=float, default=5)
    result.add_argument("--minutes", type=float, default=0, help="0 runs to a finite source disposition; a positive limit preserves resumable work.")
    result.add_argument("--github-seconds", type=int, default=300, help="Publish a live progress checkpoint at least this often while working.")
    result.add_argument("--shell-seconds", type=int, default=30)
    result.add_argument("--status", action="store_true")
    result.add_argument("--stop", action="store_true")
    result.add_argument("--console-format", choices=("human", "json"), default="human")
    return result


def normalize_disposition(value):
    result = dict(value.get("disposition", value))
    status = result.get("state") or result.get("collection_state") or result.get("status")
    if status not in TERMINAL | {"In progress", "Blocked"}:
        status = {"collected": "Complete with limitations", "complete": "Complete with limitations",
                  "excluded": "Excluded from first version", "inaccessible": "Excluded from first version",
                  "blocked": "Blocked", "prepared": "In progress", "partial": "In progress"}.get(status, "In progress")
    result["state"] = status
    result["reason"] = str(result.get("reason") or result.get("detail") or result.get("message") or result.get("closeout_basis") or "")
    return result


class CollectionCompletion:
    def __init__(self, args, state_directory, identity):
        self.args = args
        self.repository = args.repo
        self.state_directory = state_directory
        self.control = state_directory / "execution"
        self.control.mkdir(parents=True, exist_ok=True)
        self.run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-finish-" + uuid.uuid4().hex[:8]
        self.logger = EventLog(self.control / (self.run_id + ".jsonl"), args.console_format == "json")
        self.work_root = args.production_root / "execution" / state_directory.name
        self.workspace = self.work_root / "collection-finish" / args.snapshot
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.stop_event = threading.Event()
        self.publication_lock = threading.RLock()
        self.record_lock = threading.RLock()
        self.local_state_lock = threading.RLock()
        self.publisher = GitPublication(self.repository, state_directory, self.logger, publish_every=1)
        self.publication = {"state": "pending"}
        self.last_publication = 0.0
        self.last_shell = 0.0
        self.deadline = time.monotonic() + args.minutes * 60 if args.minutes else None
        self.records = {}
        self.tasks = {}
        self.pending_packages = set()
        self.started_epoch = time.time()
        self.plan_id = "collection-finish-" + args.snapshot
        self.identity = identity
        self.error = None
        self.active = {"run_id": self.run_id, "pid": os.getpid(), "phase": "collection completion",
                       "started_epoch": self.started_epoch, "started_utc": utc_now(), "plan_id": self.plan_id,
                       "log_path": str(self.logger.path)}

    def cancelled(self):
        if (self.control / "stop.json").exists() or (self.deadline and time.monotonic() >= self.deadline):
            self.stop_event.set()
        return self.stop_event.is_set()

    def summary(self, final=False):
        with self.record_lock:
            tasks = [dict(self.tasks[row]) for row, *_ in JOBS]
        counts = Counter(task["state"] for task in tasks)
        state = ("stopped" if self.cancelled() else
                 "complete" if final and tasks and counts["succeeded"] == len(tasks) else
                 "partial" if final else "running")
        return {"state": state, "counts": dict(counts), "tasks": tasks, "updated_utc": utc_now()}

    def write_local(self, final=False):
        with self.local_state_lock:
            summary = self.summary(final)
            atomic_json(self.state_directory / "workflows" / self.plan_id / "status.json", summary)
            report = {"version": VERSION, "run_id": self.run_id, "updated_utc": utc_now(), "summary": summary,
                      "collection_model_calls": 0, "model": read_spending(self.state_directory, self.run_id),
                      "publication": self.publication, "error": self.error}
            atomic_json(self.control / "latest.json", report)
            atomic_json(self.control / (self.run_id + ".json"), report)
        return report

    def progress(self, row, message):
        if self.cancelled():
            raise InterruptedError("Collection stop requested; completed work is retained")
        with self.record_lock:
            self.tasks[row]["message"] = redact(message)
            self.tasks[row]["updated_utc"] = utc_now()
        self.logger("collection_activity", task_id=f"row-{row:02d}", message=message)

    def save_records(self):
        with self.record_lock:
            document = {"version": 1, "run_version": VERSION, "snapshot": self.args.snapshot,
                        "updated_utc": utc_now(), "run_id": self.run_id, "sources": dict(self.records)}
        atomic_json(self.repository / DISPOSITIONS, document)
        return document

    def checkpoint(self, candidate):
        """Serialize manifests, publish one completed package, then reclaim it."""
        if self.cancelled():
            raise InterruptedError("Collection stopped before registration; prepared package retained")
        candidate = Path(candidate)
        if candidate.name == "package.json":
            candidate = candidate.parent
        elif (candidate / "package/package.json").is_file():
            candidate = candidate / "package"
        package = common.read(candidate / "package.json")
        with self.publication_lock:
            row = package["row"]
            integration = SimpleNamespace(repo=self.repository, snapshot=self.args.snapshot,
                                          candidate=candidate, workspace=candidate.parent / "integration")
            common.integrate(integration)
            prefix = f"snapshots/{self.args.snapshot}/{row}/"
            paths = [prefix + name for name in package["files"]]
            paths += [prefix + "manifest.json", f"snapshots/{self.args.snapshot}/manifest.json"]
            if package.get("remote_assets"):
                paths.append(prefix + "public-release-verification.json")
            paths += list(package.get("repository_files", {}))
            self.pending_packages.add(str(candidate))
            result = self.publisher.checkpoint(paths, f"register {row} collection completion batch", force=True)
            if result.get("state") == "unchanged":
                result = self.publisher.push()
            self.publication = result
            if result.get("state") != "published":
                raise RuntimeError("Package registered locally; GitHub publication pending: " + result.get("reason", result.get("state", "unknown")))
            self.reclaim()
            self.last_publication = time.monotonic()
            self.logger("collection_checkpoint", message=f"{row}: registered and published; {shutil.disk_usage(self.args.production_root).free / 1e9:.2f} GB free")
            return result

    def reclaim(self):
        if self.publication.get("state") != "published":
            return
        for candidate in list(self.pending_packages):
            try:
                common.reclaim_package(self.repository, candidate, self.work_root, self.logger)
                self.pending_packages.discard(candidate)
            except Exception as error:
                self.logger("storage_cleanup_pending", message=redact(error))

    def public_report(self, final=False):
        with self.publication_lock:
            self.save_records()
            progress_paths = refresh_progress(self.repository, self.args.snapshot)
            report = self.write_local(final)
            summary = report["summary"]
            totals = report["model"]
            archive_paths = write_public_status(self.repository, summary, totals, [], [], self.publication.get("state", "pending"))
            closeout = common.read(self.repository / "collection_records/execution/collection-closeout.json")
            public_path = self.repository / RECORD_DIRECTORY / "live-progress.json"
            atomic_json(public_path, {**report, "collection_closed": closeout["collection_closed"],
                                     "remaining_rows": closeout["remaining_rows"],
                                     "source_counts": closeout["counts"],
                                     "free_bytes": shutil.disk_usage(self.args.production_root).free})
            result = self.publisher.checkpoint([str(DISPOSITIONS), str(public_path.relative_to(self.repository)),
                       "STATUS.md", *archive_paths, *progress_paths], "record live collection completion progress", force=True)
            if result.get("state") == "unchanged":
                result = self.publisher.push()
            self.publication = result
            self.last_publication = time.monotonic()
            self.reclaim()
            self.write_local(final)
            return closeout

    def run_job(self, row, description, module_name, function_name):
        key = str(row)
        with self.record_lock:
            self.tasks[row]["state"] = "running"
            self.records[key] = {"state": "In progress", "reason": description, "row": row, "updated_utc": utc_now()}
        arguments = SimpleNamespace(repo=self.repository, snapshot=self.args.snapshot,
                    workspace=self.workspace / f"row-{row:02d}", work_root=self.work_root,
                    reserve_gb=self.args.reserve_gb, cancelled=self.cancelled)
        try:
            arguments.workspace.mkdir(parents=True, exist_ok=True)
            self.progress(row, description)
            module = importlib.import_module("adapters." + module_name)
            function = getattr(module, function_name)
            if row == 27:
                result = function(arguments)
                if result.get("registration_required"):
                    self.checkpoint(result["candidate"])
            else:
                result = function(arguments, checkpoint=self.checkpoint, progress=lambda message: self.progress(row, message))
                if result.get("registration_required"):
                    self.checkpoint(result.get("candidate") or result.get("package"))
            disposition = normalize_disposition(result)
            if disposition["state"] == "Excluded from first version":
                if not exclusion_evidence_registered(self.repository, self.args.snapshot, row, disposition):
                    raise ValueError("An exclusion needs registered source-specific request or suitability evidence and an explicit reason")
            disposition.update(row=row, updated_utc=utc_now(), executed=True)
            with self.record_lock:
                self.records[key] = disposition
                self.tasks[row].update(state="succeeded" if disposition["state"] in TERMINAL else "blocked", message=disposition["reason"])
            self.logger("collection_disposition", task_id=f"row-{row:02d}", message=disposition["state"] + ": " + disposition["reason"])
        except Exception as error:
            interrupted = isinstance(error, InterruptedError) or self.cancelled()
            detail = redact(f"{type(error).__name__}: {error}")
            frames = traceback.extract_tb(error.__traceback__)
            if frames:
                location = frames[-1]
                detail += f" at {Path(location.filename).name}:{location.lineno} ({location.name})"
            with self.record_lock:
                self.records[key] = {"row": row, "state": "In progress" if interrupted else "Blocked", "reason": detail,
                    "executed": True, "updated_utc": utc_now(), "failure_kind": "interrupted" if interrupted else "execution_or_publication",
                    "private_receipts": str(arguments.workspace)}
                self.tasks[row].update(state="interrupted" if interrupted else "failed", message=detail,
                                       log_file=str(self.logger.path))
            self.logger("collection_failed", task_id=f"row-{row:02d}", message=detail + "; independent sources continue",
                        traceback=redact(traceback.format_exc()))
        try:
            self.public_report()
        except Exception as error:
            self.logger("publication_pending", message=redact(error))

    def run(self):
        (self.control / "stop.json").unlink(missing_ok=True)
        self.publisher.synchronize()
        self.publisher.refresh_controls()
        existing_path = self.repository / DISPOSITIONS
        existing = common.read(existing_path) if existing_path.exists() else {}
        if existing.get("snapshot") == self.args.snapshot and existing.get("run_version") == VERSION:
            self.records = existing.get("sources", {})
        # A previous interruption may follow integration but precede its push.
        # Recover only explicitly integrated packages, never sweep raw staging.
        for package_path in self.workspace.glob("**/package/package.json"):
            marker = package_path.parent.parent / "integration/complete.json"
            if marker.is_file() and common.read(marker).get("registered"):
                self.pending_packages.add(str(package_path.parent))
        todo = []
        for row, description, module, action in JOBS:
            prior = self.records.get(str(row), {})
            reused = prior.get("executed") and prior.get("state") in TERMINAL
            if reused and prior["state"] == "Excluded from first version":
                reused = exclusion_evidence_registered(self.repository, self.args.snapshot, row, prior)
            self.tasks[row] = {"id": f"row-{row:02d}", "description": description, "state": "succeeded" if reused else "pending",
                               "message": prior.get("reason", "Queued for this finite completion pass")}
            if not reused:
                self.records[str(row)] = {"row": row, "state": "In progress", "reason": description, "executed": False}
                todo.append((row, description, module, action))
        atomic_json(self.control / "active.json", self.active)
        self.public_report()
        self.logger("collection_started", message=f"{len(todo)} source resolutions queued; {self.args.workers} workers; shell heartbeat {self.args.shell_seconds}s; GitHub heartbeat {self.args.github_seconds}s; 0 model calls")
        with ThreadPoolExecutor(max_workers=self.args.workers, thread_name_prefix="collection") as executor:
            futures = [executor.submit(self.run_job, *job) for job in todo]
            while not all(future.done() for future in futures):
                self.cancelled()
                self.write_local()
                now = time.monotonic()
                if now - self.last_shell >= self.args.shell_seconds:
                    with self.record_lock:
                        running = [f"row {row}: {item.get('message', item['description'])}" for row, item in self.tasks.items() if item["state"] == "running"]
                    self.logger("heartbeat", message="; ".join(running) or "Publishing completed source checkpoints")
                    self.last_shell = now
                if now - self.last_publication >= self.args.github_seconds:
                    if self.publication_lock.acquire(blocking=False):
                        try:
                            self.public_report()
                        except Exception as error:
                            self.logger("publication_pending", message=redact(error))
                            self.last_publication = now
                        finally:
                            self.publication_lock.release()
                self.stop_event.wait(1) if not self.stop_event.is_set() else time.sleep(1)
            for future in futures:
                future.result()
        closeout = self.public_report(final=True)
        closed = closeout["collection_closed"]
        published = self.publication.get("state") == "published"
        summary = self.summary(final=True)
        self.logger("collection_finished", message=(f"Collection {'closed' if closed else 'incomplete'}; remaining rows {closeout['remaining_rows']}; "
                    f"GitHub {self.publication.get('state')}; 0 model calls. Receipts retain exact exclusions and coverage limitations."))
        return 0 if closed and published and summary["state"] == "complete" else 130 if self.cancelled() else 1


def main(argv=None):
    args = parser().parse_args(argv)
    if args.reserve_gb <= 0 or args.minutes < 0 or not 30 <= args.github_seconds <= 3600 or not 5 <= args.shell_seconds <= 300:
        raise SystemExit("Use a positive disk reserve, nonnegative minutes and reasonable progress intervals.")
    os.umask(0o077)
    args.repo = args.repo.expanduser().resolve()
    args.production_root = args.production_root.expanduser().resolve()
    identity = repository_identity(args.repo)
    directory = state_path(identity)
    if args.status:
        print_execution_status(execution_status(directory), args.console_format == "json")
        return 0
    if args.stop:
        atomic_json(directory / "execution/stop.json", {"requested_utc": utc_now()})
        print("Collection stop requested; completed registrations and private receipts are retained.", flush=True)
        return 0
    try:
        import pyarrow  # The existing county Parquet headers require this environment.
    except ImportError:
        interpreter = Path.home() / "substancenet-parquet/bin/python"
        if interpreter.is_file() and str(interpreter) != sys.executable:
            checked = subprocess.run([str(interpreter), "-c", "import pyarrow"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            if checked.returncode == 0:
                os.execv(str(interpreter), [str(interpreter), "-u", str(Path(__file__).resolve()),
                                           *(sys.argv[1:] if argv is None else argv)])
        raise SystemExit("The existing substancenet-parquet Python environment with PyArrow is required to read the registered LEHD table headers.")
    if not args.production_root.is_dir() or not os.path.ismount(args.production_root) or not os.access(args.production_root, os.W_OK | os.X_OK):
        raise SystemExit("--production-root must be the mounted writable data volume.")
    directory.mkdir(parents=True, exist_ok=True)
    lock = (directory / "supervisor.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("A SubstanceNet supervisor is already running. Its work was preserved.")
    session = CollectionCompletion(args, directory, identity)
    prior_handlers = {signum: signal.signal(signum, lambda *_: session.stop_event.set()) for signum in (signal.SIGTERM, signal.SIGINT)}
    try:
        return session.run()
    except Exception as error:
        session.error = redact(f"{type(error).__name__}: {error}")
        session.logger("collection_error", message=session.error)
        if session.tasks:
            session.write_local(final=True)
        return 1
    finally:
        (session.control / "active.json").unlink(missing_ok=True)
        for signum, handler in prior_handlers.items():
            signal.signal(signum, handler)
        lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
