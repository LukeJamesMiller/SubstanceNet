"""Supervisor-owned deterministic work that continues during engineering calls.

One conversion coordinator owns production writes. Its subprocess does no model
work, shares owner pause/stop controls, and is settled before supervisor exit.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import uuid


def process_start_identity(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def command_environment(runner, operation_id):
    environment = dict(os.environ)
    release_credential = next((environment.get(name) for name in (
        "SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN")
        if environment.get(name)), None)
    for name in list(environment):
        if re.search(r"KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL", name, re.I) or name in {"GIT_ASKPASS", "SSH_ASKPASS"}:
            environment.pop(name, None)
    if release_credential:
        environment["SUBSTANCENET_RELEASE_TOKEN"] = release_credential
    environment.update(
        PYTHONDONTWRITEBYTECODE="1", GIT_TERMINAL_PROMPT="0",
        PYTHONPATH=os.pathsep.join([str(runner.repository), str(runner.work_directory),
                                  str(runner.runtime_directory), environment.get("PYTHONPATH", "")]),
        SUBSTANCENET_MASTER_WORKSPACE=str(runner.work_directory),
        SUBSTANCENET_MASTER_PROGRESS=str(runner.engine_progress_path),
        SUBSTANCENET_MASTER_RELEASE=str(runner.release_directory))
    environment.update(runner.parallel_environment(operation_id))
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "ARROW_NUM_THREADS"):
        environment[name] = "1"
    return environment


def active_conversion(runner):
    job = getattr(runner, "_background_conversion", None)
    return job if job is not None and job["process"].poll() is None else None


def conversion_operation_id(runner):
    job = active_conversion(runner)
    if job is not None:
        return job["receipt"]["operation_id"]
    if getattr(runner, "current_command", None) is not None and runner.data.get("current_operation_bulk"):
        return runner.data.get("current_operation_id")
    return None


def start_conversion(runner, source_rows, table_ids, *, guard_factory):
    poll_conversion(runner)
    if active_conversion(runner) is not None:
        return dict(runner.data["conversion_job"])
    if getattr(runner, "current_command", None) is not None and runner.data.get("current_operation_bulk"):
        return {"state": "running", "operation_id": runner.data.get("current_operation_id"),
                "message": "The existing conversion coordinator already owns production writes."}
    if runner.settings.get("action") != "run" or runner.stop_event.is_set():
        raise ValueError("Conversion follows the current owner run control.")
    if not isinstance(source_rows, list) or any(type(value) is not int or value < 1 for value in source_rows):
        raise ValueError("source_rows must be a list of positive census row numbers; [] selects all sources.")
    if not isinstance(table_ids, list) or any(not isinstance(value, str) or not value.strip() for value in table_ids):
        raise ValueError("table_ids must contain census table identities; [] selects the complete worklist.")
    if not (runner.work_directory / "inputs/catalog.sqlite3").is_file():
        raise ValueError("The existing frozen census index is not available; restore/build its metadata index first.")
    interpreter = Path.home() / "substancenet-parquet/bin/python"
    if not interpreter.is_file():
        interpreter = Path(sys.executable)
    command = [str(interpreter), str(runner.repository / "substancenet_master_dispatch.py"),
               "--repo", str(runner.repository), "--work", str(runner.work_directory),
               "--workers", str(runner.settings["requested_workers"])]
    for row in sorted(set(source_rows)):
        command += ["--source-row", str(row)]
    for identity in sorted(set(table_ids)):
        command += ["--table-id", identity]
    operation_id = uuid.uuid4().hex
    log_path = runner.task_directory / ("conversion-" + operation_id + ".log")
    environment = command_environment(runner, operation_id)
    environment["SUBSTANCENET_MASTER_SUPERVISOR_PID"] = str(os.getpid())
    identity = process_start_identity(os.getpid())
    if identity is not None:
        environment["SUBSTANCENET_MASTER_SUPERVISOR_START"] = identity
    stream = log_path.open("wb")
    os.chmod(log_path, 0o600)
    try:
        process = subprocess.Popen(command, cwd=runner.repository, env=environment,
            stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
    except BaseException:
        stream.close()
        raise
    started = time.monotonic()
    receipt = {"state": "running", "operation_id": operation_id, "pid": process.pid,
               "command": command, "log": str(log_path), "source_rows": source_rows,
               "table_ids": table_ids, "started_utc": runner.now_for_workflow(),
               "model_calls_required": 0}
    runner._background_conversion = {"process": process, "stream": stream, "receipt": receipt,
                                    "guard": guard_factory(operation_id, started), "last_probe": 0.0}
    runner.data["conversion_job"] = dict(receipt)
    runner.data.update(state="running", activity="Dispatching the retained census worklist")
    runner.log("conversion_started", operation_id=operation_id, command=command)
    runner.save()
    return dict(receipt)


def _terminate(job):
    process = job["process"]
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)


def poll_conversion(runner, *, stop=False):
    job = getattr(runner, "_background_conversion", None)
    if job is None:
        return runner.data.get("conversion_job", {"state": "idle"})
    marker = getattr(runner, "stop_path", None)
    stop = bool(stop or runner.stop_event.is_set() or runner.settings.get("action") == "stop"
                or marker is not None and marker.exists())
    process = job["process"]
    error = None
    if stop:
        _terminate(job)
    elif process.poll() is None and time.monotonic() - job["last_probe"] >= 1:
        job["last_probe"] = time.monotonic()
        progress = runner._read_engine_progress()
        identity = runner.engine_progress_path.stat().st_mtime_ns if runner.engine_progress_path.is_file() else None
        try:
            job["guard"].observe(progress, job["last_probe"], report_identity=identity)
        except RuntimeError as failure:
            error = str(failure)
            _terminate(job)
    if process.poll() is None:
        return dict(job["receipt"])
    job["stream"].close()
    path = Path(job["receipt"]["log"])
    with path.open("rb") as stream:
        size = stream.seek(0, os.SEEK_END)
        stream.seek(max(0, size - 12000))
        excerpt = runner.runtime.controls.safe_text(stream.read().decode("utf8", errors="replace"))
    receipt = {**job["receipt"], "state": "stopped" if stop else "completed" if process.returncode == 0 else "failed",
               "exit_code": process.returncode, "finished_utc": runner.now_for_workflow(),
               "output": excerpt, "output_bytes": size}
    if error:
        receipt["error"] = error
    runner.data["conversion_job"] = receipt
    if receipt["state"] == "completed" and not receipt.get("source_rows") and not receipt.get("table_ids"):
        runner.data["last_census_dispatch"] = dict(receipt)
    runner._background_conversion = None
    runner.log("conversion_finished", operation_id=receipt["operation_id"], state=receipt["state"],
               exit_code=process.returncode)
    runner.save()
    return dict(receipt)
