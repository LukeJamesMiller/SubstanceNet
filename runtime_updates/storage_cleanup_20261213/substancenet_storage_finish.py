#!/usr/bin/env python3
"""Finish an existing SubstanceNet cleanup with parallel deterministic workers."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib
import io
import json
import math
import os
from pathlib import Path
import re
import signal
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import uuid

VERSION = "2026-12-14-drive-finish-2"
MIB = 1024 * 1024
GIB = 1024 * MIB
READ_BYTES = 1024 * 1024
EMBEDDED_MODULES = {}


def load_embedded_modules():
    if not EMBEDDED_MODULES:
        return
    import base64
    import types
    import zlib
    for name, encoded in EMBEDDED_MODULES.items():
        if name not in sys.modules:
            module = types.ModuleType(name)
            module.__file__ = str(Path(__file__).resolve()) + ":" + name
            sys.modules[name] = module
            exec(compile(zlib.decompress(base64.b64decode(encoded)), module.__file__, "exec"), module.__dict__)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path, default=None):
    path = Path(path)
    if not path.is_file():
        return {} if default is None else default
    return json.loads(path.read_text())


def write_json(path, value, *, durable=True):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(prefix=".finish-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w") as stream:
            os.fchmod(stream.fileno(), 0o600)
            json.dump(value, stream, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            stream.write("\n")
            stream.flush()
            if durable:
                os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def memory_limits():
    values = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            name, amount, *_ = line.split()
            values[name.rstrip(":")] = int(amount) * 1024
    except (OSError, ValueError):
        total = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        values = {"MemTotal": total, "MemAvailable": os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")}
    total = values["MemTotal"]
    available = values.get("MemAvailable", values.get("MemFree", 0))
    cgroup_directories = [Path("/sys/fs/cgroup")]
    try:
        unified = next(line.split(":", 2)[2] for line in Path("/proc/self/cgroup").read_text().splitlines() if line.startswith("0::"))
        directory = (Path("/sys/fs/cgroup") / unified.lstrip("/")).resolve()
        if directory.is_relative_to("/sys/fs/cgroup"):
            cgroup_directories = [directory, *[p for p in directory.parents if p.is_relative_to("/sys/fs/cgroup")]]
    except (OSError, StopIteration, ValueError):
        pass
    cpu_capacity = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)
    for directory in cgroup_directories:
        try:
            maximum = (directory / "memory.max").read_text().strip()
            if maximum != "max":
                limit = int(maximum)
                current = int((directory / "memory.current").read_text())
                total = min(total, limit)
                available = min(available, max(0, limit - current))
        except (OSError, ValueError):
            pass
        try:
            quota, period = (directory / "cpu.max").read_text().split()
            if quota != "max":
                cpu_capacity = min(cpu_capacity, max(1, math.ceil(int(quota) / int(period))))
        except (OSError, ValueError):
            pass
    return {"available_bytes": max(0, available), "total_bytes": total, "cpu_capacity": max(1, cpu_capacity),
            "headroom_bytes": max(512 * MIB, total // 10)}


def process_tree_rss(process_id):
    total = 0
    pending = [int(process_id)]
    seen = set()
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        try:
            for line in Path(f"/proc/{current}/status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    total += int(line.split()[1]) * 1024
                    break
            children = Path(f"/proc/{current}/task/{current}/children").read_text().split()
            pending.extend(int(value) for value in children)
        except (OSError, ValueError):
            pass
    return total


class ArchiveDigestWriter:
    def __init__(self, stream):
        self.stream = stream
        self.sha256 = hashlib.sha256()
        self.md5 = hashlib.md5()
        self.size_bytes = 0

    def write(self, data):
        written = self.stream.write(data)
        if written != len(data):
            raise OSError("Incomplete archive write")
        self.sha256.update(data)
        self.md5.update(data)
        self.size_bytes += written
        return written

    def flush(self):
        self.stream.flush()


class ArchiveWriteError(Exception):
    pass


def worker_main(job_path, phase):
    load_embedded_modules()
    from substancenet_storage_cleanup import identity, stable_identity, safe_relative
    job_path = Path(job_path).resolve()
    job = read_json(job_path)
    status_path = job_path.with_suffix("." + phase + ".status.json")
    result_path = job_path.with_suffix("." + phase + ".result.json")
    started = time.monotonic()
    last_status = 0.0
    completed_bytes = 0
    completed_files = 0

    def report(force=False, **values):
        nonlocal last_status
        if force or time.monotonic() - last_status >= 2:
            last_status = time.monotonic()
            write_json(status_path, {"phase": phase, "pid": os.getpid(), "updated_utc": utc_now(),
                                    "elapsed_seconds": time.monotonic() - started,
                                    "completed_bytes": completed_bytes, "completed_files": completed_files,
                                    **values}, durable=False)

    try:
        report(force=True, state="running")
        if phase == "upload":
            from substancenet_drive_transfer import DriveTransfer
            transfer = DriveTransfer(job["drive_remote"], job["drive_folder_id"], job["drive_work_directory"],
                                     progress_callback=lambda *args, **kwargs: report(
                                         **(args[0] if args and isinstance(args[0], dict) else kwargs)))
            payload = job["payload"]
            path = Path(payload["path"])
            before = identity(path)
            if stable_identity(before) != stable_identity(payload["identity"]):
                raise RuntimeError("Upload source changed after its checksum was recorded")
            proof = transfer.upload_file(path, job["remote_path"], payload["sha256"], payload.get("md5"),
                                         private=job["private"])
            if stable_identity(identity(path)) != stable_identity(before):
                raise RuntimeError("Upload source changed while transferring")
            completed_bytes = payload["size_bytes"]
            completed_files = 1
            result = {"state": "complete", "proof": proof, "completed_utc": utc_now()}
        elif phase in {"pack", "hash"}:
            candidate_connection = sqlite3.connect("file:" + job["database"] + "?mode=ro", uri=True, timeout=30)
            members, reused, failures = [], [], []
            digest_writer = None
            archive_stream = None
            archive = None
            archive_path = Path(job["archive_path"]) if phase == "pack" else None
            try:
                if archive_path:
                    archive_stream = archive_path.open("xb")
                    os.chmod(archive_path, 0o600)
                    digest_writer = ArchiveDigestWriter(archive_stream)
                    archive = tarfile.open(fileobj=digest_writer, mode="w|", format=tarfile.PAX_FORMAT)
                for entry in job["files"]:
                    path = Path(entry["path"])
                    try:
                        before = identity(path)
                        if stable_identity(before) != stable_identity(entry["identity"]) or not stat.S_ISREG(before["mode"]):
                            raise RuntimeError("File changed before the assigned read")
                        if phase == "pack" and before["size_bytes"] >= job["direct_file_bytes"]:
                            raise RuntimeError("Packing member exceeds the bounded-memory file size")
                        checksum = hashlib.sha256()
                        md5 = hashlib.md5()
                        content = bytearray() if phase == "pack" else None
                        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                        with os.fdopen(descriptor, "rb") as stream:
                            from substancenet_storage_cleanup import stat_identity
                            if stable_identity(stat_identity(os.fstat(stream.fileno()))) != stable_identity(before):
                                raise RuntimeError("File identity changed while opening")
                            read_bytes = 0
                            while read_bytes < before["size_bytes"]:
                                block = stream.read(min(READ_BYTES, before["size_bytes"] - read_bytes))
                                if not block:
                                    raise RuntimeError("File was truncated during its assigned read")
                                checksum.update(block)
                                md5.update(block)
                                read_bytes += len(block)
                                completed_bytes += len(block)
                                if content is not None:
                                    content.extend(block)
                                report(path=str(path))
                            if stream.read(1):
                                raise RuntimeError("File grew during its assigned read")
                        if read_bytes != before["size_bytes"] or stable_identity(identity(path)) != stable_identity(before):
                            raise RuntimeError("File changed during its assigned read")
                        known = entry.get("sha256")
                        if known and known != checksum.hexdigest():
                            raise RuntimeError("Recorded content hash differs despite unchanged file identity")
                        member = {"path": str(path), "member": safe_relative(str(path).lstrip("/")),
                                  "sha256": checksum.hexdigest(), "md5": md5.hexdigest(),
                                  "identity": before, "size_bytes": before["size_bytes"]}
                        hint = None
                        if not entry.get("force_upload"):
                            hint = candidate_connection.execute(
                                "SELECT 1 FROM preservation_content_candidates WHERE sha256=? AND size_bytes=? "
                                "AND (?=0 OR private=1) LIMIT 1",
                                (member["sha256"], member["size_bytes"], int(job.get("requires_private", job["private"])))).fetchone()
                        if phase == "hash" or hint:
                            reused.append({**member, "candidate_hint": bool(hint)})
                        else:
                            info = tarfile.TarInfo(member["member"])
                            info.size = before["size_bytes"]
                            info.mode = stat.S_IMODE(before["mode"])
                            info.uid = before["uid"]
                            info.mtime = before["mtime_ns"] / 1_000_000_000
                            try:
                                with io.BytesIO(content) as content_stream:
                                    archive.addfile(info, content_stream)
                            except (OSError, ValueError, RuntimeError, tarfile.TarError) as error:
                                raise ArchiveWriteError("Archive write failed; partial archive must not be preserved") from error
                            members.append(member)
                        completed_files += 1
                        report(path=str(path))
                    except (OSError, ValueError, RuntimeError) as error:
                        failures.append({"path": str(path), "error": type(error).__name__ + ": " + str(error)})
                if archive:
                    archive.close()
                    archive = None
                    digest_writer.flush()
                    os.fsync(archive_stream.fileno())
                    archive_stream.close()
                    archive_stream = None
                payload = None
                if members:
                    payload = {"path": str(archive_path), "sha256": digest_writer.sha256.hexdigest(),
                               "md5": digest_writer.md5.hexdigest(), "size_bytes": digest_writer.size_bytes,
                               "identity": identity(archive_path)}
                elif archive_path:
                    archive_path.unlink()
                result = {"state": "complete", "members": members, "reused": reused, "failures": failures,
                          "payload": payload, "completed_utc": utc_now()}
            finally:
                candidate_connection.close()
                if archive:
                    archive.close()
                if archive_stream:
                    archive_stream.close()
        else:
            raise ValueError("Unsupported worker phase")
        write_json(result_path, result)
        report(force=True, state="complete")
        return 0
    except BaseException as error:
        write_json(result_path, {"state": "failed", "error": type(error).__name__ + ": " + str(error),
                                 "completed_utc": utc_now()})
        report(force=True, state="failed")
        return 1


def argument_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.home() / "SubstanceNet")
    parser.add_argument("--runtime", type=Path, default=Path.home() / "substancenet-runtime")
    parser.add_argument("--task-id", help="Resume this existing storage task; default is the saved latest task.")
    parser.add_argument("--drive-remote", default="substancenet_drive")
    parser.add_argument("--drive-folder-id", default="1bvZm4DISzN42ZxqBFVIiuROpzLsU6NMi")
    parser.add_argument("--pack-workers", type=int, help="Packing ceiling; default follows available CPU capacity.")
    parser.add_argument("--transfer-workers", type=int, help="Transfer ceiling; default is twice CPU capacity.")
    parser.add_argument("--archive-bytes", type=int, default=GIB, help="Per-archive staging target, not a total-work limit.")
    parser.add_argument("--archive-members", type=int, default=4096)
    parser.add_argument("--direct-file-bytes", type=int, default=128 * MIB)
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--worker-job", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--worker-phase", choices=("pack", "hash", "upload"), help=argparse.SUPPRESS)
    return parser


class DeterministicCleanup:
    def __init__(self, arguments):
        self.arguments = arguments
        self.repository = arguments.repo.expanduser().resolve()
        self.runtime_directory = arguments.runtime.expanduser().resolve()
        sys.path.insert(0, str(self.runtime_directory))
        load_embedded_modules()
        from substancenet_execution_state import canonical_repository_identity, state_path
        remote = subprocess.run(["git", "-C", str(self.repository), "remote", "get-url", "origin"],
                                check=True, text=True, capture_output=True).stdout.strip()
        self.state_directory = Path(state_path(canonical_repository_identity(remote)))
        self.storage_directory = self.state_directory / "storage-cleanup"
        self.latest_path = self.storage_directory / "latest.json"
        self.stop_path = self.storage_directory / "stop.json"
        latest = read_json(self.latest_path)
        self.task_id = arguments.task_id or latest.get("task_key")
        if not self.task_id or not re.fullmatch(r"[0-9a-f]{20}", self.task_id):
            raise RuntimeError("An existing storage task ID is required")
        self.task_directory = self.storage_directory / self.task_id
        self.task_path = self.task_directory / "task.json"
        self.data = read_json(self.task_path)
        self.config_path = self.task_directory / "storage-config.json"
        self.config = read_json(self.config_path)
        if not self.data or self.data.get("task_key") != self.task_id:
            raise RuntimeError("Existing task receipt is missing or does not match the selected task")
        if Path(self.config.get("repository", "")).resolve() != self.repository:
            raise RuntimeError("Storage configuration does not match this repository")
        self.work_directory = Path(self.data["work_directory"]).expanduser().resolve()
        self.finish_directory = self.work_directory / "drive-finish"
        self.jobs_directory = self.finish_directory / "jobs"
        self.payload_directory = self.finish_directory / "payloads"
        self.drive_directory = self.finish_directory / "drive"
        self.output_directory = self.repository / "storage" / "cleanup" / self.task_id
        self.lock = None
        self.gate = self.publisher = self.controls = self.drive = self.candidates = None
        self.stop_event = threading.Event()
        self.active_jobs = {}
        self.reserved_inodes = set()
        self.started = time.monotonic()
        self.last_heartbeat = self.last_publication = self.last_control_check = 0.0
        self.last_resource_sample = 0.0
        self.resource_snapshot = {}
        self.job_memory_highwater = {"pack": 256 * MIB, "hash": 64 * MIB, "upload": 128 * MIB}
        self.worker_memory_reservation = {"pack": max(256 * MIB, arguments.direct_file_bytes * 3 + 64 * MIB),
                                          "hash": 96 * MIB, "upload": 192 * MIB}
        self.initial_deleted_bytes = 0
        self.completed_this_run = 0
        self.publication_pending = False
        self.operation = "Loading the existing cleanup ledger"
        self.throttling_reason = ""
        self.failure_messages = []
        self.private_destination_available = False
        self.final_reconciliation_done = False
        self.settings = {}
        self.monitor_stop = threading.Event()
        self.monitor_thread = None
        self.last_receipt_flush = 0.0
        self.pending_retirement = set()
        self.next_publication_attempt = 0.0

    def log(self, event, **details):
        message = details.get("message") or details.get("reason") or event
        if self.controls is not None:
            from substancenet_census_controls import safe_text
            message = safe_text(str(message))
        print(utc_now() + " STORAGE " + event + " | " + str(message), flush=True)
        if self.finish_directory.is_dir():
            with (self.finish_directory / "events.jsonl").open("a") as stream:
                stream.write(json.dumps({"time": utc_now(), "event": event, "message": str(message)},
                                        ensure_ascii=False) + "\n")

    def initialize(self):
        from substancenet_census_controls import CensusControls, install_legacy_override_parser
        from substancenet_census_publication import CensusPublication
        from substancenet_storage_cleanup import StorageCleanup, RemoteClient, PreservationError
        from substancenet_drive_transfer import DriveTransfer
        from substancenet_storage_candidates import PreservationCandidates
        self.lock = (self.state_directory / "supervisor.lock").open("a")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lock.close()
            self.lock = None
            raise RuntimeError("Another SubstanceNet process owns the shared lock; this worker has not changed the task")
        for directory in (self.finish_directory, self.jobs_directory, self.payload_directory, self.drive_directory):
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        install_legacy_override_parser()
        applied = read_json(self.state_directory / "census" / "controls-applied.json")
        self.controls = CensusControls(self.repository, self.state_directory,
                                       defaults=applied.get("settings", {}), logger=self.log)
        self.control_result = self.controls.poll(fetch=False)
        self.settings = self.control_result.get("settings", {})
        self.stop_path.unlink(missing_ok=True)
        self.config.update(drive_remote=self.arguments.drive_remote,
                           drive_folder_id=self.arguments.drive_folder_id,
                           drive_work_directory=str(self.drive_directory))
        self.config["protected_paths"] = sorted(set(self.config.get("protected_paths", [])) | {
            str(self.work_directory), str(self.output_directory)})
        write_json(self.config_path, self.config)
        class MetadataClient(RemoteClient):
            def stream(self, url):
                raise PreservationError("Stored provider checksum is unavailable; this run does not download backup payloads for verification")
        self.gate = StorageCleanup(self.config_path, remote_client=MetadataClient())
        self.gate.db.executescript("""
            CREATE TABLE IF NOT EXISTS drive_finish_queue(
              path TEXT PRIMARY KEY,state TEXT NOT NULL,job_id TEXT,force_upload INTEGER NOT NULL DEFAULT 0,
              error TEXT,updated_utc TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS drive_finish_queue_state ON drive_finish_queue(state);
            CREATE TABLE IF NOT EXISTS drive_finish_jobs(
              job_id TEXT PRIMARY KEY,phase TEXT NOT NULL,state TEXT NOT NULL,job_path TEXT NOT NULL,
              error TEXT,updated_utc TEXT NOT NULL);
            """)
        self.gate.db.commit()
        self.publisher = CensusPublication(self.repository, self.state_directory, self.log,
                                            self.data.get("snapshot", "first-2025-12"),
                                            enabled=True, publish_every=1, stop_event=self.stop_event)
        self.publisher.owner_controls = self.controls
        self.drive = DriveTransfer(self.arguments.drive_remote, self.arguments.drive_folder_id,
                                   self.drive_directory, progress_callback=lambda *args, **kwargs: self.heartbeat())
        self.gate.drive_transfer = self.drive
        self.reconcile_incomplete_inventory()
        self.data.update(state="running", step=4, activity=self.operation, issue="",
                         deterministic_worker_version=VERSION, deterministic_model_calls=0,
                         deterministic_started_utc=utc_now())
        write_json(self.state_directory / "execution" / "active.json",
                   {"run_id": self.data["run_id"], "pid": os.getpid(), "phase": "storage_cleanup",
                    "source_run_id": self.data.get("source_run_id"), "started_utc": utc_now()})
        initial = self.gate.summarize()
        self.initial_deleted_bytes = initial["counts"]["deleted_bytes"]
        self.save_state(initial)
        self.heartbeat(force=True)
        self.operation = "Reading Drive destination permissions and stored checksum metadata"
        folder = self.drive.folder_info()
        self.data["drive_destination"] = {"folder_id": self.arguments.drive_folder_id,
                                          "name": folder.get("name"), "remote": self.arguments.drive_remote}
        try:
            private = self.drive.ensure_private_destination()
            self.private_destination_available = True
            self.data["drive_private_destination"] = private
        except Exception as error:
            self.private_destination_error = type(error).__name__ + ": " + str(error)
            self.log("private_destination_pending", reason=self.private_destination_error)
        self.candidates = PreservationCandidates(self.gate, progress_callback=lambda *args, **kwargs: self.tick())
        self.operation = "Matching remaining files to completed upload records"
        self.recover_jobs()
        self.recover_receipts()
        self.populate_queue(retry_held=True)
        self.recover_uploaded_holds()
        if any(self.operational_reason(row[0]) is None for row in self.gate.db.execute(
                "SELECT path FROM drive_finish_queue WHERE state='pending'")):
            self.operation = "Indexing preservation candidates for files without a reusable upload record"
            self.candidates.build()
        self.resolve_private_storage_question()
        self.publish_checkpoint("Resume deterministic Drive cleanup", required=False)
        self.monitor_thread = threading.Thread(target=self.monitor_resources, name="storage-memory-monitor", daemon=True)
        self.monitor_thread.start()

    def save_state(self, summary=None):
        if summary is None and self.gate is not None:
            summary = self.gate.summarize()
        if summary is not None:
            self.data["storage"] = summary
            counts = summary["counts"]
            self.data["remaining"] = (f"{counts['remaining_files']:,} files / {counts['remaining_bytes']:,} bytes remain; "
                                      f"{counts['deleted_files']:,} deleted; {counts['blocked_files']:,} held; "
                                      f"{counts['retained_required_files']:,} required retained.")
        self.data.update(updated_utc=utc_now(), pid=os.getpid(), activity=self.operation,
                         resources=self.resource_snapshot, deterministic_worker_version=VERSION,
                         deterministic_model_calls=0)
        write_json(self.task_path, self.data)
        write_json(self.latest_path, self.data)

    def sample_resources(self):
        if time.monotonic() - self.last_resource_sample < 2:
            return self.resource_snapshot
        limits = memory_limits()
        self.last_resource_sample = time.monotonic()
        reserved_future = 0
        active_rss = 0
        counts = {"pack": 0, "hash": 0, "upload": 0}
        for item in list(self.active_jobs.values()):
            phase = item["phase"]
            rss = process_tree_rss(item["process"].pid)
            counts[phase] += 1
            active_rss += rss
            self.job_memory_highwater[phase] = max(self.job_memory_highwater[phase], rss)
            reservation = max(self.worker_memory_reservation[phase], int(self.job_memory_highwater[phase] * 1.25))
            reserved_future += max(0, reservation - rss)
        self.resource_snapshot = {**limits, "active_pack_workers": counts["pack"] + counts["hash"],
                                  "active_transfer_workers": counts["upload"], "worker_rss_bytes": active_rss,
                                  "reserved_growth_bytes": reserved_future,
                                  "pack_ceiling": self.arguments.pack_workers or limits["cpu_capacity"],
                                  "transfer_ceiling": self.arguments.transfer_workers or 2 * limits["cpu_capacity"],
                                  "throttling_reason": self.throttling_reason}
        return self.resource_snapshot

    def heartbeat(self, force=False):
        if self.gate is None or (not force and time.monotonic() - self.last_heartbeat < 30):
            return
        self.last_heartbeat = time.monotonic()
        resources = self.sample_resources()
        summary = self.gate.summarize()
        self.save_state(summary)
        counts = summary["counts"]
        elapsed = max(1.0, time.monotonic() - self.started)
        reclaimed = counts["deleted_bytes"] - self.initial_deleted_bytes
        print(f"STORAGE {self.data.get('state')} | {self.operation}\n"
              f"Files: {counts['deleted_files']:,} deleted; {counts['remaining_files']:,} remaining; "
              f"{counts['blocked_files']:,} held | bytes remaining {counts['remaining_bytes']:,}\n"
              f"Workers: {resources.get('active_pack_workers', 0)}/{resources.get('pack_ceiling', 0)} packing/hashing; "
              f"{resources.get('active_transfer_workers', 0)}/{resources.get('transfer_ceiling', 0)} uploading | "
              f"RAM available {resources.get('available_bytes', 0)/GIB:.2f} GiB; "
              f"worker RSS {resources.get('worker_rss_bytes', 0)/GIB:.2f} GiB; "
              f"headroom {resources.get('headroom_bytes', 0)/GIB:.2f} GiB\n"
              f"Retirement throughput this launch: {reclaimed / elapsed / MIB:.1f} MiB/s; new model calls: 0\n"
              f"Capacity: {self.throttling_reason or 'Available work admitted within RAM and disk headroom'}\n"
              f"GitHub: {self.data.get('publication', {}).get('state', 'pending')}", flush=True)
        for item in self.active_jobs.values():
            status = read_json(Path(item["job_path"]).with_suffix("." + item["phase"] + ".status.json"))
            print(f"Worker {item['process'].pid}: {item['phase']} {item['job_id']} | "
                  f"{status.get('completed_files', 0)} files; {status.get('completed_bytes', 0):,} bytes | "
                  f"{status.get('path') or status.get('destination_name') or 'working'}", flush=True)

    def tick(self):
        if time.monotonic() - self.last_control_check >= 5 and self.controls is not None:
            self.control_result = self.controls.poll(fetch=False)
            self.settings = self.control_result.get("settings", {})
            self.last_control_check = time.monotonic()
        if self.stop_path.exists() or self.settings.get("action") == "stop":
            self.stop_event.set()
        self.heartbeat()
        if self.stop_event.is_set():
            raise InterruptedError("Owner stop received; completed jobs, uploads and receipts are retained")

    def can_admit(self, phase):
        resources = self.sample_resources()
        if self.settings.get("action") == "pause":
            self.throttling_reason = "Owner pause: no new jobs admitted"
            return False
        if phase == "upload":
            if resources["active_transfer_workers"] >= resources["transfer_ceiling"]:
                return False
        elif resources["active_pack_workers"] >= resources["pack_ceiling"]:
            return False
        reserve = max(self.worker_memory_reservation[phase], int(self.job_memory_highwater[phase] * 1.25))
        if resources["available_bytes"] - resources["headroom_bytes"] - resources["reserved_growth_bytes"] < reserve:
            self.throttling_reason = "Waiting for RAM headroom; active workers continue"
            return False
        if phase == "pack":
            disk = os.statvfs(self.payload_directory)
            free = disk.f_bavail * disk.f_frsize
            building = sum(item["phase"] == "pack" for item in self.active_jobs.values())
            if free < (building + 1) * self.arguments.archive_bytes + 2 * GIB:
                self.throttling_reason = "Waiting for staging space; uploads continue"
                return False
        self.throttling_reason = ""
        return True

    def write_progress(self, summary=None):
        self.save_state(summary)
        summary = self.data["storage"]
        counts = summary["counts"]
        resources = self.sample_resources()
        activity = self.operation
        state = self.data.get("state", "running")
        text = ("# SubstanceNet storage cleanup\n\n" + f"Updated UTC: {utc_now()}\n\n"
                + f"State: **{state}**. Step **{self.data.get('step', 4)}/5**.\n\n"
                + f"Current operation: {activity}\n\nRemaining: {self.data['remaining']}\n\n"
                + f"Issue: {self.data.get('issue') or 'None'}\n\n"
                + "| Work | Files | Bytes |\n|---|---:|---:|\n"
                + "\n".join(f"| {label} | {counts[files]:,} | {counts[size]:,} |" for label, files, size in [
                    ("Inventoried", "files_total", "bytes_total"),
                    ("Verified off-host", "remote_verified_files", "remote_verified_bytes"),
                    ("Newly saved", "newly_saved_files", "newly_saved_bytes"),
                    ("Deleted", "deleted_files", "deleted_bytes"),
                    ("Remaining", "remaining_files", "remaining_bytes"),
                    ("Held", "blocked_files", "blocked_bytes")])
                + f"\n\nWorkers: {resources.get('active_pack_workers', 0)} packing/hashing; "
                + f"{resources.get('active_transfer_workers', 0)} uploading. "
                + f"Available RAM: {resources.get('available_bytes', 0):,} bytes; "
                + f"worker RSS: {resources.get('worker_rss_bytes', 0):,} bytes.\n\n"
                + f"Capacity: {self.throttling_reason or 'Within measured resource headroom'}.\n\n"
                + "Routine processing is deterministic. New model calls in this launch: **0**. "
                + "Previous spending records and owner limits are retained.\n\n"
                + f"[Storage audit](storage/cleanup/{self.task_id}/)\n\nThe completed census is retained.\n")
        (self.repository / "STORAGE_CLEANUP_PROGRESS.md").write_text(text)
        status_path = self.repository / "STATUS.md"
        status = status_path.read_text()
        start, end = "<!-- substancenet-storage:start -->", "<!-- substancenet-storage:end -->"
        block = (start + "\n## Storage cleanup\n\n" + f"State: **{state}**. {activity}\n\n"
                 + "[Current operation, byte totals and storage audit](STORAGE_CLEANUP_PROGRESS.md)\n" + end)
        if start in status and end in status:
            status = status[:status.index(start)] + block + status[status.index(end) + len(end):]
        else:
            status += "\n\n" + block + "\n"
        status_path.write_text(status)
        return ["STORAGE_CLEANUP_PROGRESS.md", "STATUS.md"]

    def publish_checkpoint(self, message, *, receipts=True, required=True):
        self.tick()
        if receipts:
            exported = self.gate.export_report(self.output_directory)
            paths = list(exported["publication_paths"])
            summary = exported["summary"]
        else:
            paths = []
            summary = self.gate.summarize()
        paths.extend(self.write_progress(summary))
        if self.publication_pending and (self.repository / "QUESTIONS.md").is_file():
            self.publisher.authorize_generated_document("QUESTIONS.md", (self.repository / "QUESTIONS.md").read_bytes())
            paths.append("QUESTIONS.md")
        paths = sorted(set(paths))
        try:
            with self.publisher.authenticated():
                self.publisher.refresh_controls()
                self.publisher.commit_paths(paths, message)
                publication = self.publisher.push()
        except (OSError, RuntimeError, ValueError) as error:
            if self.stop_event.is_set() or isinstance(error, InterruptedError):
                raise
            from substancenet_census_controls import safe_text
            publication = {"state": "pending", "reason": safe_text(str(error)), "time": utc_now()}
        finally:
            # Synchronization can change HEAD/index even if the subsequent push fails.
            self.gate.git_indexes.clear()
            self.gate.git_heads.clear()
        self.data["publication"] = publication
        self.data["storage_publication_paths"] = paths
        self.last_publication = time.monotonic()
        if publication.get("state") != "published":
            self.next_publication_attempt = time.monotonic() + 60
            reason = "Restoration publication is pending: " + str(publication.get("reason", "unknown cause"))
            self.data["issue"] = reason
            self.save_state(summary)
            if required:
                raise RuntimeError(reason)
            self.log("publication_pending", reason=reason)
            return publication
        if receipts:
            self.gate.confirm_publication(publication["commit"])
        self.next_publication_attempt = 0.0
        if str(self.data.get("issue") or "").startswith("Restoration publication is pending:"):
            self.data["issue"] = ""
        if self.data.get("state") == "blocked" and not self.data.get("issue"):
            self.data["issue"] = "Cleanup remains blocked; inspect the recorded file holds and scan errors"
        self.publication_pending = False
        self.save_state(summary)
        return publication

    def monitor_resources(self):
        """Read-only procfs monitoring continues while the main thread publishes."""
        last_report = time.monotonic()
        while not self.monitor_stop.wait(5):
            try:
                resources = self.sample_resources()
                if time.monotonic() - max(self.last_heartbeat, last_report) >= 30:
                    print("STORAGE memory monitor | "
                          f"{resources['active_pack_workers']} packing/hashing; "
                          f"{resources['active_transfer_workers']} uploading; "
                          f"available RAM {resources['available_bytes']/GIB:.2f} GiB; "
                          f"worker RSS {resources['worker_rss_bytes']/GIB:.2f} GiB | "
                          f"{self.operation}", flush=True)
                    last_report = time.monotonic()
            except (OSError, ValueError, RuntimeError):
                continue

    def resolve_private_storage_question(self):
        if not self.private_destination_available:
            return
        self.controls.resolve_question("Q-053", "Owner supplied the Drive destination and completed rclone authentication. "
                                       "The deterministic cleanup worker verified a writable private destination and uses the existing cleanup authorization.")
        path = self.repository / "QUESTIONS.md"
        if path.is_file():
            existing = path.read_text()
            rendered = self.controls.render_questions(existing)
            if rendered != existing:
                path.write_text(rendered)
                self.publication_pending = True

    def source_requires_private(self, path, reason=""):
        from substancenet_storage_cleanup import private_name
        return (any(private_name(part) for part in Path(path).parts)
                or bool({part.lower() for part in Path(path).parts} &
                        {"private_quarantine", ".ssh", ".config", "private", "credentials"})
                or str(reason or "").lower().startswith(("private", "credential", "secret")))

    def mark_held(self, paths, reason):
        from substancenet_census_controls import safe_text
        reason = safe_text(str(reason))
        for path in paths:
            row = self.gate.db.execute("SELECT status FROM files WHERE path=?", (str(path),)).fetchone()
            if row is None or row["status"] in {"deleted", "retained_required", "preserved", "authorized", "unlinking"}:
                continue
            self.gate.db.execute("UPDATE files SET status='held',reason=? WHERE path=?", (reason, str(path)))
            self.gate.db.execute("UPDATE drive_finish_queue SET state='held',error=?,updated_utc=? WHERE path=?",
                                 (reason, utc_now(), str(path)))
        self.gate.db.commit()
        self.failure_messages.append(reason)
        self.log("files_held", reason=reason)

    def recover_receipts(self):
        if self.gate.db.execute("SELECT 1 FROM files WHERE status='unlinking' LIMIT 1").fetchone():
            self.operation = "Reconciling recorded interrupted deletions using file metadata"
            self.gate.inventory()
        self.pending_retirement.update(row[0] for row in self.gate.db.execute(
            "SELECT path FROM files WHERE status IN ('preserved','authorized')"))
        self.refresh_reserved_inodes()

    def reconcile_incomplete_inventory(self):
        if self.gate._get("inventory_complete"):
            return
        self.operation = "Reconciling saved inventory scan errors using file metadata"
        self.log("inventory_resume", message="Retrying the incomplete inventory once; no payload hashing or backup download")
        summary = self.gate.inventory()
        if not summary.get("inventory_complete"):
            errors = [f"{row['path']}: {row['reason']}" for row in self.gate.db.execute(
                "SELECT path,reason FROM scan_errors ORDER BY path LIMIT 5")]
            detail = "; ".join(errors) or "inspect its recorded scan errors"
            raise RuntimeError("The saved inventory remains incomplete after metadata reconciliation: " + detail)

    def populate_queue(self, *, retry_held=False):
        self.gate.db.execute("""INSERT OR IGNORE INTO drive_finish_queue(path,state,updated_utc)
            SELECT path,'pending',? FROM files WHERE status IN ('pending','held')""", (utc_now(),))
        self.gate.db.execute("""UPDATE drive_finish_queue SET state='pending',job_id=NULL,error=NULL,updated_utc=?
            WHERE state IN ('complete','held','prepared') AND path IN (SELECT path FROM files WHERE status='pending')""", (utc_now(),))
        if retry_held:
            self.gate.db.execute("""UPDATE drive_finish_queue SET state='pending',job_id=NULL,error=NULL,updated_utc=?
                WHERE state='held' AND path IN (SELECT path FROM files WHERE status IN ('pending','held'))""", (utc_now(),))
        self.gate.db.execute("""UPDATE drive_finish_queue SET state='complete',updated_utc=?
            WHERE state!='complete' AND path IN (SELECT path FROM files WHERE status IN ('deleted','retained_required'))""", (utc_now(),))
        self.gate.db.commit()

    def stop_owned_worker(self, process_id, job_path):
        if not process_id or int(process_id) <= 1:
            return
        try:
            command = Path(f"/proc/{int(process_id)}/cmdline").read_bytes().split(b"\0")
            if b"--worker-job" not in command or os.fsencode(str(job_path)) not in command:
                return
            if Path(f"/proc/{int(process_id)}").stat().st_uid != os.getuid():
                return
            os.killpg(int(process_id), signal.SIGTERM)
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline and Path(f"/proc/{int(process_id)}").exists():
                time.sleep(0.1)
            if Path(f"/proc/{int(process_id)}").exists():
                os.killpg(int(process_id), signal.SIGKILL)
        except (OSError, ValueError):
            pass

    def recover_jobs(self):
        for row in self.gate.db.execute("SELECT * FROM drive_finish_jobs WHERE state NOT IN ('complete','held')").fetchall():
            job_path = Path(row["job_path"])
            if not job_path.is_relative_to(self.jobs_directory) or not job_path.is_file():
                raise RuntimeError("A saved cleanup job descriptor is missing or outside its private work directory")
            job = read_json(job_path)
            phase = row["phase"]
            status = read_json(job_path.with_suffix("." + phase + ".status.json"))
            self.stop_owned_worker(status.get("pid"), job_path)
            result = read_json(job_path.with_suffix("." + phase + ".result.json"))
            if result.get("state") == "complete":
                state = "ready"
            else:
                state = "queued"
                if phase == "pack":
                    archive = Path(job["archive_path"])
                    if archive.is_relative_to(self.payload_directory):
                        archive.unlink(missing_ok=True)
                job_path.with_suffix("." + phase + ".result.json").unlink(missing_ok=True)
            for entry in job["files"]:
                self.reserved_inodes.add((entry["identity"]["device"], entry["identity"]["inode"]))
            self.gate.db.execute("UPDATE drive_finish_jobs SET state=?,error=NULL,updated_utc=? WHERE job_id=?",
                                 (state, utc_now(), row["job_id"]))
        self.gate.db.commit()

    def recover_uploaded_holds(self):
        """Reuse completed uploads whose source registration was previously held.

        The recorded member digest and identity are sufficient to select a replay.
        process_ready_jobs performs fresh destination verification and the usual
        preparation gate; this step neither reads payloads nor authorizes unlink.
        """
        held_paths = {row[0] for row in self.gate.db.execute("SELECT path FROM files WHERE status='held'")}
        if not held_paths:
            return {"jobs": 0, "files": 0}
        self.gate.git_indexes.clear()
        self.gate.git_heads.clear()
        claimed_paths = set()
        for row in self.gate.db.execute(
                "SELECT job_path FROM drive_finish_jobs WHERE state IN ('queued','running','ready')"):
            job = read_json(row[0])
            claimed_paths.update(entry["path"] for entry in job["files"])
        recovered_jobs = recovered_files = 0
        saved_jobs = self.gate.db.execute(
            "SELECT * FROM drive_finish_jobs WHERE phase='upload' AND state IN ('complete','held') "
            "ORDER BY updated_utc DESC,job_id DESC").fetchall()
        for row in saved_jobs:
            self.tick()
            job_path = Path(row["job_path"])
            if (job_path.is_symlink() or not job_path.is_file()
                    or job_path.parent.resolve() != self.jobs_directory.resolve()
                    or job_path.name != row["job_id"] + ".json"):
                self.log("saved_upload_unavailable", message="Saved upload descriptor is missing or outside its private job directory")
                continue
            result_path = job_path.with_suffix(".upload.result.json")
            if result_path.is_symlink() or not result_path.is_file():
                continue
            try:
                job = read_json(job_path)
                result = read_json(result_path)
                proof, payload = result.get("proof", {}), job.get("payload", {})
                if (result.get("state") != "complete" or proof.get("kind") != "drive"
                        or not re.fullmatch(r"[0-9a-f]{64}", str(payload.get("sha256", "")))
                        or proof.get("sha256") != payload["sha256"]
                        or not isinstance(payload.get("size_bytes"), int)
                        or isinstance(payload["size_bytes"], bool) or payload["size_bytes"] < 0
                        or proof.get("size_bytes") != payload["size_bytes"]):
                    continue
                source_paths = {entry["path"] for entry in job["files"]}
                members = job.get("members") or [job["direct_member"]]
                selected_paths = []
                for member in members:
                    path = member["path"]
                    if path not in held_paths or path in claimed_paths or path not in source_paths:
                        continue
                    if not job.get("members") and (path != payload.get("path")
                            or member["sha256"] != payload["sha256"] or member["size_bytes"] != payload["size_bytes"]):
                        continue
                    try:
                        self.seed_worker_hash(member, persist=False)
                    except (OSError, ValueError, RuntimeError, KeyError):
                        # A stale upload does not supersede the current source version.
                        continue
                    selected_paths.append(path)
                if not selected_paths:
                    continue
                job["recovered_registration_paths"] = sorted(set(selected_paths))
                job["recovered_registration_utc"] = utc_now()
                write_json(job_path, job)
                self.gate.db.execute(
                    "UPDATE drive_finish_jobs SET state='ready',error=NULL,updated_utc=? WHERE job_id=?",
                    (utc_now(), row["job_id"]))
                for path in job["recovered_registration_paths"]:
                    self.gate.db.execute("""INSERT INTO drive_finish_queue(path,state,job_id,force_upload,error,updated_utc)
                        VALUES (?,'assigned',?,0,NULL,?) ON CONFLICT(path) DO UPDATE SET
                        state='assigned',job_id=excluded.job_id,force_upload=0,error=NULL,updated_utc=excluded.updated_utc""",
                                         (path, row["job_id"], utc_now()))
                claimed_paths.update(selected_paths)
                recovered_jobs += 1
                recovered_files += len(set(selected_paths))
            except (OSError, ValueError, TypeError, KeyError) as error:
                self.log("saved_upload_unavailable", message=f"{row['job_id']}: {type(error).__name__}; normal preservation remains available")
        self.gate.db.commit()
        self.refresh_reserved_inodes()
        result = {"jobs": recovered_jobs, "files": recovered_files}
        self.data["recovered_upload_registration"] = result
        if recovered_files:
            self.log("upload_registration_recovered", message=f"Reusing {recovered_jobs} completed uploads for {recovered_files} held files; metadata registration only")
        return result

    def operational_reason(self, path):
        path = Path(path)
        if not path.is_relative_to(self.repository):
            return None
        relative = path.relative_to(self.repository).as_posix()
        roots = {"AGENTS.md", "OVERRIDES.md", "QUESTIONS.md", "STATUS.md", "REPORT.md", "CENSUS.md",
                 "STORAGE_CLEANUP.md", "STORAGE_CLEANUP_PROGRESS.md", "MANIFEST.json", ".gitignore", ".gitattributes",
                 "substancenet_census_closeout.py", "substancenet_storage_finish.py"}
        if relative in roots or relative.startswith(("protocols/", "runtime_updates/storage_cleanup_20261213/")):
            return "Current cleanup runtime, owner control, or restoration documentation required on this droplet"
        return None

    def seed_worker_hash(self, member, *, persist=True):
        from substancenet_storage_cleanup import identity, stable_identity, canonical, PreservationError
        checksum = str(member.get("sha256", ""))
        before = member["identity"]
        if not re.fullmatch(r"[0-9a-f]{64}", checksum) or not stat.S_ISREG(before["mode"]):
            raise PreservationError("Worker result lacks a regular-file identity and SHA-256")
        row = self.gate._row(member["path"])
        current = identity(member["path"])
        if member["size_bytes"] != current["size_bytes"] or not self.gate._identity_matches(json.loads(row["identity"]), before):
            raise PreservationError("Worker result does not match the inventoried source")
        if not self.gate._identity_matches(before, current):
            raise PreservationError("Source changed after the worker read")
        if row["sha256"] and row["hash_identity"] and self.gate._identity_matches(json.loads(row["hash_identity"]), current) and row["sha256"] != checksum:
            raise PreservationError("Worker checksum conflicts with the valid saved checksum")
        if persist:
            self.gate.db.execute("UPDATE files SET sha256=?,hash_identity=?,identity=? WHERE path=?",
                                 (checksum, canonical(stable_identity(current)), canonical(current), str(member["path"])))
        return current

    def prepare_candidate(self, member, destination, *, private=False, newly_saved=False):
        from substancenet_storage_cleanup import PreservationError
        current = self.seed_worker_hash(member)
        checksum, size = member["sha256"], member["size_bytes"]
        if destination["kind"] == "archive_member":
            archive = destination["archive"]
            current_archive = self.gate._destination(archive, archive["size_bytes"], archive["sha256"])
            proof = self.gate._destination({**destination, "archive": current_archive}, size, checksum)
            if private and current_archive.get("private") is not True:
                raise PreservationError("Private original requires verified private archive access")
            receipt = self.gate._save_prepared(Path(member["path"]), proof, checksum, current, newly_saved)
        elif destination["kind"] == "github_split" and destination.get("ordered_parts_verified") is True:
            if private:
                raise PreservationError("Private original cannot use a public split archive")
            proof = self.gate._destination(destination, size, checksum)
            receipt = self.gate._save_prepared(Path(member["path"]), proof, checksum, current, newly_saved)
        else:
            if private and destination["kind"] != "drive":
                raise PreservationError("Private original requires private Drive storage")
            supplied = {**destination, **({"private": True} if private else {})}
            if member.get("md5") and supplied.get("kind") == "drive":
                supplied.setdefault("md5", member["md5"])
            receipt = self.gate.prepare(member["path"], supplied, newly_saved=newly_saved)
        self.candidates.register_receipt(receipt)
        self.pending_retirement.add(member["path"])
        self.gate.db.execute("UPDATE drive_finish_queue SET state='prepared',error=NULL,updated_utc=? WHERE path=?",
                             (utc_now(), member["path"]))
        return receipt

    def try_existing_copy(self, member, *, private=False):
        from substancenet_storage_cleanup import PreservationError
        try:
            for destination in self.candidates.candidates(member["sha256"], member["size_bytes"], private=private):
                try:
                    with self.gate.batch_preparation():
                        self.prepare_candidate(member, destination, private=private)
                    return True
                except (OSError, ValueError, RuntimeError, KeyError) as error:
                    self.log("candidate_unavailable", message=f"{member['path']}: {type(error).__name__}: {error}")
                self.tick()
        except (OSError, ValueError, RuntimeError, KeyError) as error:
            if isinstance(error, InterruptedError):
                raise
            self.log("candidate_lookup_unavailable", message=f"{member['path']}: {type(error).__name__}: {error}")
        return False

    def finish_job(self, job_id, job, *, held=False):
        self.gate.db.execute("UPDATE drive_finish_jobs SET state=?,updated_utc=? WHERE job_id=?",
                             ("held" if held else "complete", utc_now(), job_id))
        self.gate.db.commit()
        self.refresh_reserved_inodes()

    def refresh_reserved_inodes(self):
        self.reserved_inodes = {(row[0], row[1]) for row in self.gate.db.execute(
            "SELECT device,inode FROM files WHERE status IN ('preserved','authorized','unlinking')")}
        for row in self.gate.db.execute("SELECT job_path FROM drive_finish_jobs WHERE state IN ('queued','running','ready')"):
            job = read_json(row[0])
            self.reserved_inodes.update((entry["identity"]["device"], entry["identity"]["inode"]) for entry in job["files"])

    def collect_workers(self):
        for job_id, item in list(self.active_jobs.items()):
            code = item["process"].poll()
            if code is None:
                continue
            item["log_stream"].close()
            result_path = Path(item["job_path"]).with_suffix("." + item["phase"] + ".result.json")
            result = read_json(result_path)
            if result.get("state") == "complete" and code == 0:
                self.gate.db.execute("UPDATE drive_finish_jobs SET state='ready',updated_utc=? WHERE job_id=?", (utc_now(), job_id))
            else:
                reason = result.get("error") or f"Worker exited with code {code}; inspect its private task log"
                job = read_json(item["job_path"])
                affected = (job.get("members") or [job["direct_member"]]) if item["phase"] == "upload" else job["files"]
                self.mark_held([entry["path"] for entry in affected], reason)
                self.finish_job(job_id, job, held=True)
            del self.active_jobs[job_id]
            self.last_resource_sample = 0.0
        self.gate.db.commit()

    def launch_job(self, row):
        phase, job_id, job_path = row["phase"], row["job_id"], row["job_path"]
        if not self.can_admit(phase):
            return False
        log_stream = Path(job_path).with_suffix("." + phase + ".worker.log").open("ab")
        os.chmod(log_stream.name, 0o600)
        process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--worker-job", job_path,
                                    "--worker-phase", phase], stdin=subprocess.DEVNULL, stdout=log_stream,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        self.active_jobs[job_id] = {"job_id": job_id, "job_path": job_path, "phase": phase,
                                    "process": process, "log_stream": log_stream}
        self.gate.db.execute("UPDATE drive_finish_jobs SET state='running',updated_utc=? WHERE job_id=?", (utc_now(), job_id))
        self.gate.db.commit()
        self.last_resource_sample = 0.0
        self.log("worker_started", message=f"{phase} worker {process.pid}: {job_id}")
        return True

    def queue_job(self, entries, phase, *, requires_private):
        job_id = uuid.uuid4().hex
        job_path = self.jobs_directory / (job_id + ".json")
        job = {"version": VERSION, "job_id": job_id, "created_utc": utc_now(), "files": entries,
               "database": str(self.gate.session / "storage.sqlite"),
               "archive_path": str(self.payload_directory / (job_id + ".tar")),
               "drive_remote": self.arguments.drive_remote, "drive_folder_id": self.arguments.drive_folder_id,
               "drive_work_directory": str(self.drive_directory),
               "requires_private": requires_private, "private": self.private_destination_available,
               "direct_file_bytes": self.arguments.direct_file_bytes}
        write_json(job_path, job)
        self.gate.db.execute("INSERT INTO drive_finish_jobs(job_id,phase,state,job_path,updated_utc) VALUES (?,?,'queued',?,?)",
                             (job_id, phase, str(job_path), utc_now()))
        for entry in entries:
            self.reserved_inodes.add((entry["identity"]["device"], entry["identity"]["inode"]))
            self.gate.db.execute("UPDATE drive_finish_queue SET state='assigned',job_id=?,updated_utc=? WHERE path=?",
                                 (job_id, utc_now(), entry["path"]))
        self.gate.db.commit()
        return self.gate.db.execute("SELECT * FROM drive_finish_jobs WHERE job_id=?", (job_id,)).fetchone()

    def admit_new_job(self):
        from substancenet_storage_cleanup import identity
        if not self.can_admit("hash"):
            return False
        backlog = self.gate.db.execute("SELECT COUNT(*) FROM drive_finish_jobs WHERE state IN ('queued','ready','running')").fetchone()[0]
        resources = self.sample_resources()
        if backlog >= resources["pack_ceiling"] + 2 * resources["transfer_ceiling"]:
            self.throttling_reason = "Transfer backlog is full; uploads continue before more archives are staged"
            return False
        rows = self.gate.db.execute("""SELECT f.*,q.force_upload FROM drive_finish_queue q JOIN files f USING(path)
            WHERE q.state='pending' AND f.status IN ('pending','held') ORDER BY f.size DESC,f.path LIMIT ?""",
                                   (max(4096, self.arguments.archive_members * 2),)).fetchall()
        entries, total, required, phase = [], 0, None, None
        handled = False
        for row in rows:
            self.tick()
            inode = (row["device"], row["inode"])
            if inode in self.reserved_inodes:
                continue
            private = self.source_requires_private(row["path"], row["reason"])
            if required is not None and private != required:
                continue
            if private and not self.private_destination_available:
                self.mark_held([row["path"]], "Private Drive destination unavailable: " + self.private_destination_error)
                handled = True
                continue
            try:
                current = identity(row["path"])
                if not self.gate._identity_matches(json.loads(row["identity"]), current):
                    raise RuntimeError("Source changed since inventory; final metadata reconciliation will reconsider it")
                if not stat.S_ISREG(current["mode"]):
                    raise RuntimeError("Source is no longer a regular file")
                reason = self.operational_reason(row["path"])
                if reason:
                    with self.gate.batch_preparation():
                        self.gate.retain_required([row["path"]], reason)
                    self.gate.db.execute("UPDATE drive_finish_queue SET state='complete',updated_utc=? WHERE path=?", (utc_now(), row["path"]))
                    self.gate.db.commit()
                    handled = True
                    if not entries:
                        return True
                    continue
                known = row["sha256"] if row["sha256"] and row["hash_identity"] and self.gate._identity_matches(json.loads(row["hash_identity"]), current) else None
                member = {"path": row["path"], "identity": current, "size_bytes": current["size_bytes"],
                          "sha256": known, "force_upload": bool(row["force_upload"])}
                if known and not member["force_upload"] and self.try_existing_copy(member, private=private):
                    handled = True
                    if not entries:
                        return True
                    continue
                proposed_phase = "hash" if current["size_bytes"] >= self.arguments.direct_file_bytes else "pack"
                if phase and proposed_phase != phase:
                    continue
                if proposed_phase == "pack" and not self.can_admit("pack"):
                    return handled
                if entries and (total + current["size_bytes"] > self.arguments.archive_bytes or len(entries) >= self.arguments.archive_members):
                    break
                required, phase = private, proposed_phase
                entries.append(member)
                total += current["size_bytes"]
                if phase == "hash":
                    break
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                if isinstance(error, InterruptedError):
                    raise
                self.mark_held([row["path"]], type(error).__name__ + ": " + str(error))
                handled = True
        if entries:
            job = self.queue_job(entries, phase, requires_private=required)
            self.launch_job(job)
            return True
        return handled

    def process_ready_jobs(self):
        recovered_git_cache_cleared = False
        for row in self.gate.db.execute("SELECT * FROM drive_finish_jobs WHERE state='ready' ORDER BY updated_utc").fetchall():
            self.tick()
            job_path = Path(row["job_path"])
            job = read_json(job_path)
            result = read_json(job_path.with_suffix("." + row["phase"] + ".result.json"))
            if result.get("state") != "complete":
                raise RuntimeError("Ready cleanup job has no complete durable result")
            if row["phase"] == "upload":
                proof = result["proof"]
                selected_paths = job.get("recovered_registration_paths")
                if selected_paths is not None:
                    selected_paths = set(selected_paths)
                    if not recovered_git_cache_cleared:
                        self.gate.git_indexes.clear()
                        self.gate.git_heads.clear()
                        recovered_git_cache_cleared = True
                    try:
                        # A saved upload result is only a locator. If its current
                        # remote bytes cannot be verified, preserve these sources
                        # through the ordinary upload queue instead of holding them
                        # indefinitely on stale evidence.
                        current_proof = self.gate._destination(proof, proof["size_bytes"], proof["sha256"])
                        proof = {**current_proof, "newly_saved": proof.get("newly_saved", True)}
                    except (OSError, ValueError, RuntimeError, KeyError) as error:
                        if isinstance(error, InterruptedError):
                            raise
                        for path in selected_paths:
                            self.gate.db.execute("""UPDATE drive_finish_queue SET state='pending',job_id=NULL,
                                force_upload=1,error=NULL,updated_utc=? WHERE path=? AND path IN
                                (SELECT path FROM files WHERE status IN ('pending','held'))""", (utc_now(), path))
                        self.finish_job(row["job_id"], job, held=True)
                        self.log("saved_upload_needs_backup", message=f"{row['job_id']}: saved destination is unavailable; "
                                 f"{len(selected_paths)} files returned to the backup queue ({type(error).__name__})")
                        continue
                if job.get("members"):
                    valid = []
                    for member in job["members"]:
                        if selected_paths is not None and member["path"] not in selected_paths:
                            continue
                        current = self.gate.db.execute("SELECT status FROM files WHERE path=?", (member["path"],)).fetchone()
                        if current and current["status"] in {"deleted", "retained_required", "preserved", "authorized"}:
                            continue
                        try:
                            self.seed_worker_hash(member, persist=False)
                            valid.append(member)
                        except (OSError, ValueError, RuntimeError, KeyError) as error:
                            self.mark_held([member["path"]], type(error).__name__ + ": " + str(error))
                    if valid:
                        try:
                            with self.gate.batch_preparation():
                                self.gate.prepare_built_archive(proof, valid, newly_saved=proof.get("newly_saved", True))
                                for member in valid:
                                    saved = json.loads(self.gate._row(member["path"])["receipt"])
                                    self.candidates.register_receipt(saved)
                                    self.pending_retirement.add(member["path"])
                                    self.gate.db.execute("UPDATE drive_finish_queue SET state='prepared',updated_utc=? WHERE path=?", (utc_now(), member["path"]))
                        except (OSError, ValueError, RuntimeError, KeyError) as error:
                            # One dirty tracked file must not stop independent archive members.
                            for member in valid:
                                try:
                                    with self.gate.batch_preparation():
                                        self.gate.prepare_built_archive(proof, [member], newly_saved=proof.get("newly_saved", True))
                                        saved = json.loads(self.gate._row(member["path"])["receipt"])
                                        self.candidates.register_receipt(saved)
                                    self.pending_retirement.add(member["path"])
                                    self.gate.db.execute("UPDATE drive_finish_queue SET state='prepared',updated_utc=? WHERE path=?", (utc_now(), member["path"]))
                                except (OSError, ValueError, RuntimeError, KeyError) as member_error:
                                    self.mark_held([member["path"]], type(member_error).__name__ + ": " + str(member_error))
                else:
                    member = job["direct_member"]
                    current = self.gate.db.execute("SELECT status FROM files WHERE path=?", (member["path"],)).fetchone()
                    if ((selected_paths is not None and member["path"] not in selected_paths)
                            or current and current["status"] in {"deleted", "retained_required", "preserved", "authorized"}):
                        self.finish_job(row["job_id"], job)
                        continue
                    try:
                        with self.gate.batch_preparation():
                            self.prepare_candidate(member, proof, private=job["requires_private"], newly_saved=proof.get("newly_saved", True))
                    except (OSError, ValueError, RuntimeError, KeyError) as error:
                        self.mark_held([member["path"]], type(error).__name__ + ": " + str(error))
                self.finish_job(row["job_id"], job)
                self.gate.db.commit()
                continue
            for failure in result.get("failures", []):
                self.mark_held([failure["path"]], failure["error"])
            direct = None
            for member in result.get("reused", []):
                existing = self.gate.db.execute("SELECT status FROM files WHERE path=?", (member["path"],)).fetchone()
                if existing and existing["status"] in {"deleted", "retained_required", "preserved", "authorized"}:
                    continue
                if self.try_existing_copy(member, private=job["requires_private"]):
                    continue
                if row["phase"] == "hash":
                    direct = member
                else:
                    self.gate.db.execute("UPDATE drive_finish_queue SET state='pending',job_id=NULL,force_upload=1,updated_utc=? WHERE path=?",
                                         (utc_now(), member["path"]))
            if direct:
                job["direct_member"] = direct
                job["payload"] = {"path": direct["path"], "sha256": direct["sha256"], "md5": direct["md5"],
                                  "size_bytes": direct["size_bytes"], "identity": direct["identity"]}
                suffix = ".bin"
            elif result.get("payload"):
                job["payload"] = result["payload"]
                job["members"] = result["members"]
                suffix = ".tar"
            else:
                self.finish_job(row["job_id"], job)
                continue
            recovery_suffix = ("-recovery-" + job["job_id"]
                               if any(entry.get("force_upload") for entry in job["files"]) else "")
            job["remote_path"] = f"cleanup/{self.task_id}/objects/{job['payload']['sha256']}{recovery_suffix}{suffix}"
            write_json(job_path, job)
            self.gate.db.execute("UPDATE drive_finish_jobs SET phase='upload',state='queued',updated_utc=? WHERE job_id=?",
                                 (utc_now(), row["job_id"]))
            self.gate.db.commit()

    def retire_prepared(self, *, force=False):
        unpublished = self.gate.db.execute("SELECT 1 FROM files WHERE receipt IS NOT NULL AND publication_commit IS NULL LIMIT 1").fetchone()
        ready = self.gate.db.execute("SELECT 1 FROM files WHERE status IN ('preserved','authorized') LIMIT 1").fetchone()
        if not unpublished and not ready:
            return
        if not force and time.monotonic() - self.last_receipt_flush < 30:
            return
        if not force and time.monotonic() < self.next_publication_attempt:
            return
        self.operation = "Publishing incremental restoration receipts before retiring verified originals"
        publication = self.publish_checkpoint("Record verified storage destinations", required=False)
        if publication.get("state") != "published":
            return
        self.operation = "Retiring originals with published restoration receipts"
        worker_inodes = set()
        for row in self.gate.db.execute("SELECT job_path FROM drive_finish_jobs WHERE state IN ('queued','running','ready')"):
            job = read_json(row[0])
            worker_inodes.update((entry["identity"]["device"], entry["identity"]["inode"]) for entry in job["files"])
        eligible = [row["path"] for row in self.gate.db.execute("SELECT path,device,inode FROM files WHERE status='authorized'")
                    if (row["device"], row["inode"]) not in worker_inodes]
        if eligible:
            self.gate.retire(eligible)
        self.pending_retirement.clear()
        self.gate.db.execute("""UPDATE drive_finish_queue SET state='complete',error=NULL,updated_utc=?
            WHERE state!='complete' AND path IN (SELECT path FROM files WHERE status IN ('deleted','retained_required'))""", (utc_now(),))
        self.gate.db.execute("""UPDATE drive_finish_queue SET state='held',updated_utc=?
            WHERE state='prepared' AND path IN (SELECT path FROM files WHERE status='held')""", (utc_now(),))
        self.gate.db.commit()
        self.refresh_reserved_inodes()
        self.last_receipt_flush = time.monotonic()
        self.cleanup_staged_archives()
        self.heartbeat(force=True)

    def cleanup_staged_archives(self):
        for row in self.gate.db.execute("SELECT job_path FROM drive_finish_jobs WHERE state='complete'"):
            job = read_json(row["job_path"])
            if not job.get("members"):
                continue
            archive = Path(job["payload"]["path"])
            if not archive.is_relative_to(self.payload_directory) or not archive.is_file():
                continue
            all_published = all(self.gate.db.execute(
                "SELECT 1 FROM files WHERE path=? AND receipt IS NOT NULL AND publication_commit IS NOT NULL AND publication_path IS NOT NULL",
                (member["path"],)).fetchone() for member in job["members"])
            if all_published:
                archive.unlink()
                self.log("staging_retired", message=f"Removed verified generated archive {archive.name}")

    def verify_final_publication(self, publication):
        commit = publication["commit"]
        verified = []
        with self.publisher.authenticated():
            if self.publisher.git("merge-base", "--is-ancestor", commit, "origin/main", check=False)[0]:
                raise RuntimeError("Final audit commit is not present on origin/main")
            for relative in self.data["storage_publication_paths"]:
                path = self.repository / relative
                actual = self.publisher.git("hash-object", "--", relative)
                expected = self.publisher.git("rev-parse", commit + ":" + relative)
                if path.is_symlink() or actual != expected:
                    raise RuntimeError("Final audit file differs from its published Git blob: " + relative)
                verified.append({"path": relative, "git_blob": actual, "bytes": path.stat().st_size})
        return {**publication, "verified_paths": verified}

    def run(self):
        self.initialize()
        while True:
            self.tick()
            self.operation = "Packing and transferring remaining files within measured RAM and disk capacity"
            self.collect_workers()
            self.process_ready_jobs()
            self.retire_prepared()
            if time.monotonic() - self.last_publication >= 300:
                self.publish_checkpoint("Report parallel storage cleanup progress", required=False)
            for row in self.gate.db.execute("SELECT * FROM drive_finish_jobs WHERE state='queued' ORDER BY CASE phase WHEN 'upload' THEN 0 ELSE 1 END,updated_utc").fetchall():
                self.launch_job(row)
            admitted = self.admit_new_job()
            if admitted:
                continue
            pending = self.gate.db.execute("SELECT COUNT(*) FROM drive_finish_queue WHERE state='pending'").fetchone()[0]
            jobs = self.gate.db.execute("SELECT COUNT(*) FROM drive_finish_jobs WHERE state IN ('queued','running','ready')").fetchone()[0]
            if not pending and not jobs and not self.active_jobs:
                self.retire_prepared(force=True)
                if not self.final_reconciliation_done:
                    self.operation = "Final file metadata reconciliation; no corpus rehash or backup download"
                    self.gate.verify_completion(require_complete=False)
                    self.final_reconciliation_done = True
                    self.populate_queue()
                    if self.gate.db.execute("SELECT 1 FROM drive_finish_queue WHERE state='pending' LIMIT 1").fetchone():
                        self.final_reconciliation_done = False
                        continue
                summary = self.gate.summarize()
                if summary["complete"]:
                    self.data.update(state="complete", step=5, issue="")
                    self.operation = "Cleanup complete; all inventoried originals are preserved and retired or required operational files"
                    publication = self.publish_checkpoint("Complete storage cleanup and publish final restoration audit")
                    publication = self.verify_final_publication(publication)
                    missing = self.gate.db.execute("""SELECT COUNT(*) FROM files WHERE status IN ('deleted','retained_required')
                        AND (receipt IS NULL OR publication_commit IS NULL OR publication_path IS NULL)""").fetchone()[0]
                    if missing or self.gate.db.execute("SELECT 1 FROM publication_shards WHERE publication_commit IS NULL LIMIT 1").fetchone():
                        raise RuntimeError("Final cleanup contains unpublished preservation receipts")
                    self.data.update(verification={**summary, "publication": publication}, publication=publication)
                    self.controls.acknowledge_instruction_review(self.controls.planning_revision, "in_effect",
                        "Storage preservation and cleanup verified; incremental audit published on GitHub.", worker_revision=VERSION)
                    self.save_state(summary)
                    self.heartbeat(force=True)
                    return 0
                self.data.update(state="blocked", issue="Remaining files have concrete recorded holds; independent work is complete")
                self.operation = "Completed all currently actionable cleanup; inspect the specific held-file reasons"
                self.publish_checkpoint("Report remaining storage cleanup blockers")
                self.heartbeat(force=True)
                return 2
            time.sleep(0.5)

    def close(self):
        self.monitor_stop.set()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=1)
        for item in list(self.active_jobs.values()):
            self.stop_owned_worker(item["process"].pid, Path(item["job_path"]))
            try:
                item["process"].wait(timeout=3)
            except subprocess.TimeoutExpired:
                pass
            item["log_stream"].close()
        if self.gate:
            self.gate.close()
        active_path = self.state_directory / "execution" / "active.json"
        active = read_json(active_path)
        if active.get("pid") == os.getpid() and active.get("phase") == "storage_cleanup":
            active_path.unlink(missing_ok=True)
        if self.lock:
            fcntl.flock(self.lock, fcntl.LOCK_UN)
            self.lock.close()


def main(argv=None):
    arguments = argument_parser().parse_args(argv)
    if arguments.worker_job:
        if not arguments.worker_phase:
            raise SystemExit("--worker-phase is required for a worker job")
        return worker_main(arguments.worker_job, arguments.worker_phase)
    for name in ("pack_workers", "transfer_workers", "archive_bytes", "archive_members", "direct_file_bytes"):
        value = getattr(arguments, name)
        if value is not None and value <= 0:
            raise SystemExit("Worker ceilings and archive sizes must be positive")
    cleanup = DeterministicCleanup(arguments)
    if arguments.status:
        data = read_json(cleanup.task_path)
        print(f"STORAGE {data.get('state')} | step {data.get('step')}/5\n"
              f"Updated UTC: {data.get('updated_utc')}\nCurrent: {data.get('activity')}\n"
              f"Remaining: {data.get('remaining')}\nIssue: {data.get('issue') or 'None'}", flush=True)
        if data.get("resources"):
            print("Resources: " + json.dumps(data["resources"], sort_keys=True), flush=True)
        return 0
    if arguments.stop:
        write_json(cleanup.stop_path, {"requested_utc": utc_now(), "reason": "Owner requested stop"})
        print("Stop recorded. Completed transfer results and published receipts remain resumable.", flush=True)
        return 0
    def stop(signum, frame):
        cleanup.stop_event.set()
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    try:
        return cleanup.run()
    except Exception as error:
        stopped = isinstance(error, InterruptedError) or cleanup.stop_event.is_set()
        from substancenet_census_controls import safe_text
        reason = safe_text(type(error).__name__ + ": " + str(error))
        if cleanup.gate is not None:
            cleanup.data.update(state="paused" if stopped else "blocked", issue=reason)
            cleanup.operation = "Stopped with completed results retained for resume" if stopped else "Cleanup stopped at a concrete operational error"
            cleanup.save_state()
            cleanup.write_progress()
            cleanup.heartbeat(force=True)
        print("STORAGE " + reason, file=sys.stderr, flush=True)
        return 130 if stopped else 1
    finally:
        cleanup.close()


if __name__ == "__main__":
    raise SystemExit(main())


