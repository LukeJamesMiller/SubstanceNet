"""Small durable index of existing tool-execution receipts.

This records what a tool returned, not whether a scientific task is complete.
The original tool-*.json remains canonical. Initial recovery considers at most
150 recent receipt files once; normal operation indexes each new receipt by path.
No dataset, source payload, or old receipt corpus is scanned during queries.
"""
import codecs
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import threading


MAX_INITIAL_RECEIPTS = 150
MAX_RESULTS = 6
MAX_READ_BYTES = 12000
MAX_INDEX_TEXT_BYTES = 65536
MAX_RECEIPT_INDEX_BYTES = 2 * 1024 * 1024
_OMISSION = "\n[Excerpt shortened; read the saved receipt for the exact result.]\n"
_CONTEXT_ARCHIVE = re.compile(r"context-exchange-[0-9a-f]{64}\.json\Z")


class ActionHistoryError(ValueError):
    """A requested receipt cannot be safely indexed or read."""


def _bounded_text(value, limit):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    raw = text.encode("utf-8")
    if len(raw) <= limit:
        return text
    allowance = max(0, limit - len(_OMISSION.encode("utf-8")))
    head = allowance * 2 // 3
    tail = allowance - head
    return raw[:head].decode("utf-8", errors="ignore") + _OMISSION + (
        raw[-tail:].decode("utf-8", errors="ignore") if tail else "")


def _positive_limit(value, maximum, name):
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"{name} must be an integer from 1 through {maximum}")
    return value


class ActionHistory:
    def __init__(self, directory):
        self.directory = Path(directory).expanduser().resolve()
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.database_path = self.directory / "action-history.sqlite3"
        self.database_path.touch(mode=0o600, exist_ok=True)
        self.database_path.chmod(0o600)
        self._lock = threading.RLock()
        self.connection = sqlite3.connect(self.database_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS actions(
                call_id TEXT PRIMARY KEY,
                tool_name TEXT NOT NULL,
                description TEXT NOT NULL,
                execution_time TEXT NOT NULL,
                occurred_ns INTEGER NOT NULL,
                receipt_path TEXT UNIQUE NOT NULL,
                receipt_name TEXT NOT NULL,
                size_bytes INTEGER NOT NULL,
                mtime_ns INTEGER NOT NULL,
                summary_json TEXT NOT NULL,
                search_text TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS actions_recent ON actions(occurred_ns DESC);
            CREATE INDEX IF NOT EXISTS actions_receipt_name ON actions(receipt_name);
        """)
        self.database_path.chmod(0o600)
        saved = self.connection.execute("SELECT value FROM metadata WHERE key='receipt_roots'").fetchone()
        self.receipt_roots = {Path(p) for p in json.loads(saved[0])} if saved else set()
        self.receipt_roots.add(self.directory)
        self._save_roots()

    def _save_roots(self):
        with self.connection:
            self.connection.execute("INSERT OR REPLACE INTO metadata VALUES ('receipt_roots',?)",
                                    (json.dumps(sorted(str(p) for p in self.receipt_roots)),))

    def _receipt_path(self, value):
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = self.directory / path
        path = path.resolve()
        if (not any(path.is_relative_to(root) for root in self.receipt_roots)
                or not (re.fullmatch(r"tool-[A-Za-z0-9_-]+\.json", path.name)
                        or _CONTEXT_ARCHIVE.fullmatch(path.name))):
            raise ActionHistoryError("Expected an existing tool receipt or context archive within a registered task directory")
        return path

    def import_recent_receipts(self, taskdir, limit=MAX_INITIAL_RECEIPTS):
        """One bounded recovery import; later calls do not rescan old receipts."""
        limit = _positive_limit(limit, MAX_INITIAL_RECEIPTS, "limit")
        root = Path(taskdir).expanduser().resolve()
        if not root.is_dir():
            raise ActionHistoryError("The task receipt directory does not exist")
        marker = "imported_receipts:" + str(root)
        with self._lock:
            prior = self.connection.execute("SELECT value FROM metadata WHERE key=?", (marker,)).fetchone()
            if prior:
                return {"state": "already_imported", **json.loads(prior[0])}
            self.receipt_roots.add(root)
            self._save_roots()
            candidates = []
            for path in root.glob("tool-*.json"):
                if path.is_file() and not path.is_symlink():
                    candidates.append((path.stat().st_mtime_ns, path.name, path))
            candidates.sort(reverse=True)
            counts = {"considered": 0, "indexed": 0, "unchanged": 0, "skipped": 0}
            for _, _, path in candidates[:limit]:
                counts["considered"] += 1
                try:
                    outcome = self.record(path)
                except (OSError, ValueError, UnicodeError):
                    counts["skipped"] += 1
                    continue
                key = outcome["state"] if outcome["state"] in {"indexed", "unchanged"} else "skipped"
                counts[key] += 1
            with self.connection:
                self.connection.execute("INSERT INTO metadata VALUES (?,?)", (marker, json.dumps(counts)))
            return {"state": "imported", **counts}

    def record(self, receipt_path):
        """Index a completed tool receipt once; leave the full result on disk."""
        with self._lock:
            path = self._receipt_path(receipt_path)
            stat = path.stat()
            existing = self.connection.execute("SELECT call_id,size_bytes,mtime_ns FROM actions WHERE receipt_path=?",
                                               (str(path),)).fetchone()
            if existing and (existing["size_bytes"], existing["mtime_ns"]) == (stat.st_size, stat.st_mtime_ns):
                return {"state": "unchanged", "call_id": existing["call_id"], "receipt_reference": str(path)}
            if stat.st_size > MAX_RECEIPT_INDEX_BYTES:
                return {"state": "not_indexed", "reason": "Receipt exceeds the bounded metadata-indexing size; read it by reference",
                        "receipt_reference": str(path), "size_bytes": stat.st_size}
            raw = path.read_bytes()
            after = path.stat()
            if (after.st_size, after.st_mtime_ns) != (stat.st_size, stat.st_mtime_ns):
                raise ActionHistoryError("Receipt changed during indexing; preserve it and retry indexing only")
            receipt = json.loads(raw)
            if receipt.get("state") != "completed":
                return {"state": "not_indexed", "reason": "Tool receipt is not completed", "receipt_reference": str(path)}
            call = receipt.get("call")
            if not isinstance(call, dict) or not isinstance(call.get("call_id"), str) or not call["call_id"]:
                raise ActionHistoryError("Completed receipt lacks its function call identity")
            call_id, name = call["call_id"], call.get("name")
            if not isinstance(name, str) or not name:
                raise ActionHistoryError("Completed receipt lacks its tool name")
            conflict = self.connection.execute("SELECT receipt_path FROM actions WHERE call_id=?", (call_id,)).fetchone()
            if conflict and conflict[0] != str(path):
                raise ActionHistoryError("Call identity is already bound to a different receipt")
            arguments = call.get("arguments", {})
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except ValueError:
                    pass
            description = arguments.get("description", "") if isinstance(arguments, dict) else ""
            description = _bounded_text(description or name, 1000)
            result = receipt.get("result")
            result_map = result if isinstance(result, dict) else {}
            execution_time = receipt.get("time")
            try:
                instant = datetime.fromisoformat(execution_time.replace("Z", "+00:00"))
                if instant.tzinfo is None:
                    instant = instant.replace(tzinfo=timezone.utc)
                occurred_ns = int(instant.timestamp() * 1_000_000_000)
            except (AttributeError, TypeError, ValueError, OverflowError):
                occurred_ns = stat.st_mtime_ns
                execution_time = datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat()
            excerpt = result_map.get("output", result_map.get("error", result))
            result_state = result_map.get("state")
            command_exit_code = result_map.get("exit_code")
            summary = {"evidence_kind": "tool_execution_receipt", "call_id": call_id, "tool_name": name,
                       "description": description, "time": execution_time, "receipt_state": "completed",
                       "tool_result_state": result_state if isinstance(result_state, (str, int, bool, type(None))) else _bounded_text(result_state, 300),
                       "command_exit_code": command_exit_code if type(command_exit_code) is int else None,
                       "result_excerpt": _bounded_text(excerpt, 1800), "receipt_reference": str(path)}
            if isinstance(arguments, dict) and isinstance(arguments.get("command"), str):
                summary["command_excerpt"] = _bounded_text(arguments["command"], 500)
            # Each category gets its own bounded share; long source code in a
            # write_file argument must not crowd the result out of the index.
            search_text = "\n".join((name, description, _bounded_text(arguments, 16000),
                                       _bounded_text(result, 47000))).casefold()
            search_text = _bounded_text(search_text, MAX_INDEX_TEXT_BYTES)
            summary["indexed_text_shortened"] = (
                _OMISSION.casefold() in search_text or stat.st_size > MAX_INDEX_TEXT_BYTES)
            with self.connection:
                self.connection.execute("""INSERT OR REPLACE INTO actions VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (call_id, name, description, execution_time, occurred_ns, str(path), path.name,
                     stat.st_size, stat.st_mtime_ns, json.dumps(summary, ensure_ascii=False), search_text))
            return {"state": "indexed", "call_id": call_id, "receipt_reference": str(path)}

    def search(self, query, limit=MAX_RESULTS):
        limit = _positive_limit(limit, MAX_RESULTS, "limit")
        if not isinstance(query, str) or len(query) > 500:
            raise ValueError("query must be text of at most 500 characters")
        words = list(dict.fromkeys(re.findall(r"[\w./:-]+", query.casefold())))[:12]
        if not words:
            return self.recent_summary(limit)
        clause = " AND ".join("instr(search_text, ?) > 0" for _ in words)
        with self._lock:
            rows = self.connection.execute(
                f"SELECT summary_json FROM actions WHERE {clause} ORDER BY occurred_ns DESC,call_id ASC LIMIT ?",
                (*words, limit)).fetchall()
            return [json.loads(row[0]) for row in rows]

    def recent_summary(self, limit=MAX_RESULTS):
        limit = _positive_limit(limit, MAX_RESULTS, "limit")
        with self._lock:
            rows = self.connection.execute(
                "SELECT summary_json FROM actions ORDER BY occurred_ns DESC,call_id ASC LIMIT ?", (limit,)).fetchall()
            return [json.loads(row[0]) for row in rows]

    def _resolve_reference(self, reference):
        if not isinstance(reference, str) or not reference:
            raise ValueError("Supply a saved call_id or receipt reference")
        rows = self.connection.execute(
            "SELECT call_id,receipt_path FROM actions WHERE call_id=? OR receipt_path=? OR receipt_name=?",
            (reference, reference, reference)).fetchall()
        if len(rows) > 1:
            raise ActionHistoryError("Receipt name is ambiguous; use its call_id or complete reference")
        if rows:
            return rows[0]["call_id"], self._receipt_path(rows[0]["receipt_path"])
        if reference.startswith(("tool-", "context-exchange-")) or "/" in reference or "\\" in reference:
            path = self._receipt_path(reference)
            if path.is_file():
                return None, path
        else:
            name = "tool-" + hashlib.sha256(reference.encode()).hexdigest()[:24] + ".json"
            candidates = [root / name for root in self.receipt_roots if (root / name).is_file()]
            if len(candidates) == 1:
                return reference, self._receipt_path(candidates[0])
        raise ActionHistoryError("No saved action receipt matches that reference")

    def read(self, reference, start_byte=0, max_bytes=MAX_READ_BYTES):
        """Read an exact bounded slice of canonical receipt JSON, not rerun it.

        Return actual UTF-8 boundaries and next_byte for continuation. A caller
        may redact returned text using its established credential filter.
        """
        max_bytes = _positive_limit(max_bytes, MAX_READ_BYTES, "max_bytes")
        if type(start_byte) is not int or start_byte < 0:
            raise ValueError("start_byte must be a nonnegative integer")
        with self._lock:
            call_id, path = self._resolve_reference(reference)
            before = path.stat()
            actual_start = min(start_byte, before.st_size)
            with path.open("rb") as stream:
                # If a manually supplied offset bisects a character, include
                # that character intact and report its actual starting byte.
                while 0 < actual_start < before.st_size:
                    stream.seek(actual_start)
                    if stream.read(1)[0] & 0xC0 != 0x80:
                        break
                    actual_start -= 1
                stream.seek(actual_start)
                raw = stream.read(max_bytes)
            decoder = codecs.getincrementaldecoder("utf-8")()
            content = decoder.decode(raw, final=False)
            consumed = len(raw) - len(decoder.getstate()[0])
            if raw and not consumed:
                raise ValueError("max_bytes is too small for the next UTF-8 character; request at least four bytes")
            after = path.stat()
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ActionHistoryError("Receipt changed during reading; retry the read without rerunning the action")
            next_byte = actual_start + consumed
            context_archive = bool(_CONTEXT_ARCHIVE.fullmatch(path.name))
            return {"evidence_kind": "completed_context_exchange" if context_archive else "tool_execution_receipt", "call_id": call_id,
                    "receipt_reference": str(path), "content_kind": "saved_context_exchange_json" if context_archive else "saved_receipt_json",
                    "content": content, "requested_start_byte": start_byte,
                    "start_byte": actual_start, "next_byte": next_byte,
                    "total_bytes": before.st_size, "has_more": next_byte < before.st_size}

    def close(self):
        with self._lock:
            if self.connection is not None:
                self.connection.close()
                self.connection = None

