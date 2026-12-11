"""Shared local state and short, deterministic console reporting."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo


VERSION = "2026-12-execution-11"


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def canonical_repository_identity(remote_url):
    match = re.fullmatch(r"git@github\.com:(.+)", remote_url, re.I)
    if match:
        name = match.group(1)
    else:
        parsed = urlsplit(remote_url)
        if parsed.hostname is None or parsed.hostname.lower() != "github.com":
            return remote_url
        if parsed.password or (parsed.username and parsed.scheme != "ssh") or parsed.query or parsed.fragment:
            raise ValueError("Keep credentials out of the Git origin URL.")
        name = parsed.path
    name = name.strip("/").lower()
    if name.endswith(".git"):
        name = name[:-4]
    if len(name.split("/")) != 2:
        raise ValueError("GitHub origin must identify one owner and repository.")
    return "github.com/" + name


def state_path(identity):
    return Path.home() / ".substancenet-runtime" / hashlib.sha256(identity.encode()).hexdigest()[:16]


def secret_values():
    return sorted({value for name, value in os.environ.items()
                   if len(value) >= 8 and any(part in name.upper() for part in ("TOKEN", "PASSWORD", "SECRET", "API_KEY"))}, key=len, reverse=True)


def redact(value):
    text = str(value)
    for secret in secret_values():
        text = text.replace(secret, "[REDACTED]")
    return re.sub(r"(?i)(https?://)[^/\s:@]+:[^/\s@]+@", r"\1[REDACTED]@", text)


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        os.chmod(temporary, 0o600)
        stream.write(redact(json.dumps(value, indent=2, ensure_ascii=False)) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def read_spending(state_directory, run_id=None):
    """Read the existing ledger without creating or altering it."""
    path = Path(state_directory) / "spending.sqlite3"
    if not path.is_file():
        return {"project_usd": 0.0, "run_usd": 0.0, "pending_requests": 0}
    connection = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        row = connection.execute("SELECT COALESCE(SUM(charge_usd),0), SUM(CASE WHEN state='pending' THEN 1 ELSE 0 END), COALESCE(SUM(CASE WHEN run_id=? THEN charge_usd ELSE 0 END),0) FROM requests", (run_id,)).fetchone()
        return {"project_usd": float(row[0]), "pending_requests": int(row[1] or 0), "run_usd": float(row[2])}
    finally:
        connection.close()


class EventLog:
    def __init__(self, path, json_console=False, timezone_name="America/Chicago"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.json_console = json_console
        self.lock = threading.RLock()
        self.timezone = ZoneInfo(timezone_name)
        self.activity_path = self.path.parent / "activity.json"
        self.last_activity_write = 0.0

    def __call__(self, event, **details):
        record = json.loads(redact(json.dumps({"time": utc_now(), "event": event, **details}, default=str)))
        with self.lock:
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            if event not in {"workflow_output", "shell_output"} or time.monotonic()-self.last_activity_write >= 1:
                activity = {key: value for key, value in record.items()
                            if key in {"time", "event", "role", "task_id", "description", "message", "summary", "state", "seconds", "counts", "active_tasks"}}
                for key in ("message", "summary", "description"):
                    if key in activity:
                        activity[key] = str(activity[key])[:500]
                atomic_json(self.activity_path, activity)
                self.last_activity_write = time.monotonic()
            if self.json_console:
                print(json.dumps(record, ensure_ascii=False), flush=True)
                return
            label = str(details.get("description") or details.get("task") or details.get("task_id") or details.get("role") or "")
            message = str(details.get("message") or details.get("summary") or details.get("reason") or details.get("output") or details.get("line") or "")
            if event == "api_finish":
                message = f"${details.get('cost_usd', 0):.4f}; run ${details.get('run_usd', 0):.2f}"
            elif event == "api_start":
                message = "Worker-count coordination review" if details.get("role") == "worker_coordinator" else "Sol implementation/debugging call"
            elif event in {"workflow_heartbeat", "heartbeat"}:
                message = message or json.dumps({k: v for k, v in details.items() if k in {"active", "running", "completed", "seconds", "counts"}}, default=str)
            label = redact(label)[:180]
            message = redact(message).replace("\r", "")[-1400:]
            title = event.replace("_", " ")
            print(f"{datetime.now(self.timezone).strftime('%H:%M:%S %Z')}  {title}" + (f" | {label}" if label else "") + (f" | {message}" if message else ""), flush=True)
