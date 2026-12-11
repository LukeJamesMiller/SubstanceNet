#!/usr/bin/env python3
"""Resume FCC historical records through bounded public SODA2 JSON pages."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import fcntl
import gzip
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

VERSION = "2026-12-fcc-api-pages-1"
PAGE_SIZE = 50_000
REQUEST_ATTEMPTS = 4
REQUEST_INTERVAL_SECONDS = 2
SOCKET_TIMEOUT_SECONDS = 600
TIMEOUT_RECOVERY_COOLDOWN_SECONDS = 300
MAX_RESPONSE_BYTES = 64_000_000
MAX_DECODED_PAGE_BYTES = 128_000_000
WORKSPACE_LIMIT_BYTES = 12_000_000_000
FREE_RESERVE_BYTES = 5_000_000_000
USER_AGENT = "SubstanceNet-collector (research dataset; University of Missouri-Kansas City)"
SAFE_HEADERS = ("Content-Type", "Content-Encoding", "Content-Length", "ETag", "Last-Modified",
                "Retry-After", "X-SODA2-Secondary-Last-Modified")
TRANSIENT_HTTP = {408, 429, 500, 502, 503, 504}


class FCCPageTransportHold(RuntimeError):
    pass


class FCCPageTimeoutError(FCCPageTransportHold):
    """A bounded timeout recovery window failed and needs executable repair."""


def request_attempt_window(history):
    """Keep one additional timeout window per consecutive failure sequence."""
    attempts = history["attempts"]
    start = 0
    for index, attempt in enumerate(attempts):
        if attempt.get("status") == "received":
            start = index + 1
    recovered = False
    windows = history.get("timeout_recovery_windows", [])
    if not isinstance(windows, list):
        raise ValueError("FCC timeout recovery history is invalid")
    for window in windows:
        first = window.get("first_attempt_index") if isinstance(window, dict) else None
        if type(first) is not int or not 0 <= first <= len(attempts):
            raise ValueError("FCC timeout recovery window has an invalid attempt boundary")
        if first >= start:
            start, recovered = first, True
    return start, recovered


def timeout_only_window(attempts):
    """Recognize recorded socket timeouts without reopening HTTP access holds."""
    failed = [attempt for attempt in attempts if attempt.get("status") != "interrupted"]
    return bool(failed) and all(attempt.get("status") == "failed"
        and attempt.get("error") == "TimeoutError"
        and attempt.get("http_status") in (None, 200)
        and not attempt.get("permanent") for attempt in failed)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


def now():
    return datetime.now(timezone.utc).isoformat()


def read_json(path, default=None):
    return json.loads(Path(path).read_text()) if Path(path).is_file() else default


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
    os.replace(temporary, path)


def payload_sha256(body):
    return hashlib.sha256(body).hexdigest()


def api_address(dataset_id):
    if not re.fullmatch(r"[a-z0-9]{4}-[a-z0-9]{4}", dataset_id):
        raise ValueError("Invalid FCC dataset identifier")
    return "https://opendata.fcc.gov/resource/" + dataset_id + ".json"


def page_address(dataset_id, fields, cursor, page_size):
    if not fields or any(not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", field) for field in fields):
        raise ValueError("FCC field identifier cannot be selected explicitly")
    query = {"$select": ":id," + ",".join(fields), "$order": ":id ASC", "$limit": str(page_size)}
    if cursor is not None:
        if not isinstance(cursor, str) or not 0 < len(cursor) <= 200 or any(ord(c) < 32 for c in cursor):
            raise ValueError("Invalid FCC opaque row cursor")
        query["$where"] = ":id > '" + cursor.replace("'", "''") + "'"
    return api_address(dataset_id) + "?" + urlencode(query)


def retry_after_seconds(value):
    if not value:
        return 0
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        try:
            return max(0, parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError):
            return 300


class RequestClient:
    """Persist attempt and cooldown state; never restart a completed dataset."""

    def __init__(self, directory, *, cooldown_path=None, pacing_path=None):
        self.directory = Path(directory)
        self.requests_directory = self.directory / "requests"
        self.requests_directory.mkdir(parents=True, exist_ok=True)
        self.cooldown_path = (Path(cooldown_path) if cooldown_path is not None
                              else self.directory.parent.parent / "fcc-api-cooldown.json")
        self.pacing_path = (Path(pacing_path) if pacing_path is not None
                           else self.directory / "request-pacing.json")
        self.cooldown_path.parent.mkdir(parents=True, exist_ok=True)
        self.pacing_path.parent.mkdir(parents=True, exist_ok=True)
        self.opener = build_opener(NoRedirect())

    @contextmanager
    def _cooldown_lock(self):
        """Hold only while reading or updating the small shared cooldown record."""
        path = self.cooldown_path.with_suffix(".lock")
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _wait(self):
        # Ordinary spacing is per release. A publisher Retry-After or an old
        # saved host cooldown remains shared across concurrent FCC releases.
        while True:
            with self._cooldown_lock():
                cooldown = read_json(self.cooldown_path, {})
                pacing = read_json(self.pacing_path, {})
                current = time.time()
                remaining = max(cooldown.get("until", 0), pacing.get("until", 0),
                                pacing.get("last_request", 0) + REQUEST_INTERVAL_SECONDS) - current
                if remaining <= 0:
                    save_json(self.pacing_path, {"last_request": current, "until": 0})
                    return
            if remaining >= 10:
                print(f"FCC API cooldown: {remaining:.0f} seconds", flush=True)
            time.sleep(min(30, remaining))

    def _defer(self, delay, *, shared=False):
        with self._cooldown_lock():
            current = time.time()
            path = self.cooldown_path if shared else self.pacing_path
            previous = read_json(path, {})
            save_json(path, {"last_request": max(previous.get("last_request", 0), current),
                             "until": max(previous.get("until", 0), current + delay)})

    def request(self, address, key, *, max_bytes=MAX_RESPONSE_BYTES, response_validator=json.loads):
        """Return a complete response or hold after bounded, durable retries."""
        if not address.startswith("https://opendata.fcc.gov/") or not re.fullmatch(r"[A-Za-z0-9_.-]+", key):
            raise ValueError("Unexpected FCC request identity")
        path = self.requests_directory / (key + ".json")
        history = read_json(path, {"address": address, "attempts": []})
        if history.get("address") != address or not isinstance(history.get("attempts"), list):
            raise ValueError("FCC request receipt conflicts with its saved query")
        if history["attempts"] and history["attempts"][-1].get("permanent"):
            attempt = history["attempts"][-1]
            raise FCCPageTransportHold(f"FCC paginated transfer hold: HTTP {attempt.get('http_status')}; "
                                       f"request {key}; see {path}")
        # Callers already own the edition/partition lock. A saved "started"
        # entry therefore belongs to a prior process, not an active request.
        interrupted = False
        for previous in history["attempts"]:
            if previous.get("status") == "started":
                previous.update(status="interrupted", recovered_from_status="started",
                                recovered_utc=now())
                interrupted = True
        if interrupted:
            save_json(path, history)
        window_start, recovered = request_attempt_window(history)
        consecutive = len(history["attempts"]) - window_start
        while True:
            if consecutive >= REQUEST_ATTEMPTS:
                attempts = history["attempts"][window_start:]
                if timeout_only_window(attempts):
                    if recovered:
                        raise FCCPageTimeoutError(
                            f"FCC timeout recovery exhausted: request {key}; "
                            f"{REQUEST_ATTEMPTS} attempts in the recovery window; "
                            f"completed pages retained; see {path}")
                    timestamps = []
                    for previous in attempts:
                        for field in ("ended_utc", "started_utc"):
                            value = previous.get(field)
                            if isinstance(value, str):
                                try:
                                    timestamps.append(datetime.fromisoformat(value).timestamp())
                                except ValueError:
                                    pass
                    last_attempt = max(timestamps) if timestamps else time.time()
                    remaining = last_attempt + TIMEOUT_RECOVERY_COOLDOWN_SECONDS - time.time()
                    if remaining > 0:
                        self._defer(remaining)
                    window_start = len(history["attempts"])
                    history.setdefault("timeout_recovery_windows", []).append(dict(
                        first_attempt_index=window_start, opened_utc=now(),
                        previous_window_start=window_start - consecutive,
                        maximum_attempts=REQUEST_ATTEMPTS,
                        socket_timeout_seconds=SOCKET_TIMEOUT_SECONDS))
                    save_json(path, history)
                    recovered, consecutive = True, 0
                    print(f"FCC API {key}: opening one timeout recovery window "
                          f"({REQUEST_ATTEMPTS} attempts, {SOCKET_TIMEOUT_SECONDS}s socket timeout); "
                          "attempt history and completed pages retained", flush=True)
                else:
                    raise FCCPageTransportHold(
                        f"FCC paginated transfer hold: request {key} exhausted "
                        f"{REQUEST_ATTEMPTS} attempts; completed pages retained; see {path}")
            self._wait()
            attempt = {"started_utc": now(), "status": "started", "http_status": None, "bytes": 0}
            history["attempts"].append(attempt)
            consecutive += 1
            save_json(path, history)
            headers = {"Accept": "application/json", "Accept-Encoding": "gzip", "User-Agent": USER_AGENT}
            token = os.environ.get("SOCRATA_APP_TOKEN") or os.environ.get("FCC_APP_TOKEN")
            if token:
                headers["X-App-Token"] = token
            body = bytearray()
            try:
                with self.opener.open(Request(address, headers=headers), timeout=SOCKET_TIMEOUT_SECONDS) as response:
                    attempt["http_status"] = response.status
                    attempt["headers"] = {key: response.headers[key] for key in SAFE_HEADERS if key in response.headers}
                    if response.status != 200:
                        raise ValueError(f"Unexpected FCC response status {response.status}")
                    if response.headers.get_content_type() != "application/json":
                        raise ValueError("FCC API did not return JSON")
                    encoding = response.headers.get("Content-Encoding", "identity").lower()
                    if encoding not in {"gzip", "identity"}:
                        raise ValueError("FCC API returned an unsupported content encoding")
                    length = response.headers.get("Content-Length")
                    if length is not None and int(length) > max_bytes:
                        raise ValueError("FCC API page exceeds the bounded response size")
                    while True:
                        chunk = response.read(min(1024 * 1024, max_bytes + 1 - len(body)))
                        if not chunk:
                            break
                        body.extend(chunk)
                        if len(body) > max_bytes:
                            raise ValueError("FCC API page exceeds the bounded response size")
                    if not body or (length is not None and len(body) != int(length)):
                        raise http.client.IncompleteRead(bytes(body))
                decoded = decoded_response(bytes(body), {"content_encoding": encoding})
                response_validator(decoded)
                attempt.update(status="received", ended_utc=now(), bytes=len(body), content_encoding=encoding)
                save_json(path, history)
                return bytes(body), dict(attempt)
            except HTTPError as error:
                attempt.update(http_status=error.code, error=f"HTTP {error.code}",
                               headers={key: error.headers[key] for key in SAFE_HEADERS if key in error.headers},
                               permanent=error.code not in TRANSIENT_HTTP)
            except (URLError, TimeoutError, ConnectionError, http.client.HTTPException,
                    EOFError, gzip.BadGzipFile, json.JSONDecodeError) as error:
                attempt["error"] = type(error).__name__
                if isinstance(error, URLError) and isinstance(error.reason, TimeoutError):
                    attempt.update(error="TimeoutError", wrapped_error="URLError")
            except BaseException:
                attempt.update(status="interrupted", ended_utc=now(), bytes=len(body))
                save_json(path, history)
                raise
            attempt.update(status="failed", ended_utc=now(), bytes=len(body))
            save_json(path, history)
            if attempt.get("permanent"):
                raise FCCPageTransportHold(f"FCC paginated transfer hold: HTTP {attempt['http_status']}; "
                                           f"request {key}; see {path}")
            delay = max(min(300, 15 * 2 ** (consecutive - 1)),
                        retry_after_seconds(attempt.get("headers", {}).get("Retry-After")))
            self._defer(delay, shared=(attempt.get("http_status") == 429 or
                                      "Retry-After" in attempt.get("headers", {})))
            print(f"FCC API {key}: {attempt['error']}; attempt {consecutive}/{REQUEST_ATTEMPTS}; "
                  f"completed pages retained", flush=True)


def decoded_response(body, receipt, maximum=MAX_DECODED_PAGE_BYTES):
    if receipt.get("content_encoding", "identity") == "gzip":
        import io
        with gzip.GzipFile(fileobj=io.BytesIO(body)) as stream:
            decoded = stream.read(maximum + 1)
    else:
        decoded = body
    if len(decoded) > maximum:
        raise ValueError("FCC decoded page exceeds its memory bound")
    return decoded


def source_metadata(profile, dataset_id):
    if profile.get("id") != dataset_id or type(profile.get("rowsUpdatedAt")) is not int:
        raise ValueError("FCC metadata lacks the selected dataset identity or revision")
    columns = [{key: column.get(key) for key in ("id", "position", "fieldName", "name", "dataTypeName")}
               for column in profile.get("columns", [])
               if column.get("fieldName") and not column["fieldName"].startswith(":")]
    columns.sort(key=lambda column: column.get("position", 0))
    fields = [column["fieldName"] for column in columns]
    if not fields or len(fields) != len(set(fields)) or not {"blockcode", "stateabbr"} <= set(fields):
        raise ValueError("FCC API schema lacks its native geography fields")
    identity = {"dataset_id": dataset_id, "rowsUpdatedAt": profile["rowsUpdatedAt"],
                "columns": [{key: column[key] for key in ("id", "fieldName", "dataTypeName")} for column in columns]}
    return fields, columns, identity


def validate_page(body, fields, cursor, maximum_rows, *, rows=None, validate_geography=True):
    rows = json.loads(body) if rows is None else rows
    if not isinstance(rows, list) or not rows or len(rows) > maximum_rows:
        raise ValueError("FCC API page is empty, oversized, or not a record array")
    allowed, identifiers = set(fields) | {":id"}, set()
    for row in rows:
        if not isinstance(row, dict) or set(row) - allowed:
            raise ValueError("FCC API page fields differ from its selected schema")
        identifier = row.get(":id")
        if not isinstance(identifier, str) or not identifier or identifier in identifiers or identifier == cursor:
            raise ValueError("FCC API page has a missing, duplicate, or repeated boundary row identifier")
        identifiers.add(identifier)
        # Numeric-looking source identifiers remain strings. Nulls and omitted
        # source fields are preserved exactly in the saved JSON response.
        block = row.get("blockcode")
        state = row.get("stateabbr")
        if validate_geography and (not isinstance(block, str) or not re.fullmatch(r"[0-9]{15}", block)):
            raise ValueError("FCC API page has an invalid native block identifier")
        if validate_geography and (not isinstance(state, str) or not re.fullmatch(r"[A-Z]{2}", state)):
            raise ValueError("FCC API page has an invalid native state label")
    # Socrata's row_identifier ordering is opaque, not Python string ordering.
    return len(rows), rows[0][":id"], rows[-1][":id"]


def _saved_pages(directory, state):
    """Check small receipts and file sizes; do not reread completed payloads."""
    rows, cursor, boundaries = 0, None, set()
    pages = state.get("pages")
    if not isinstance(pages, list):
        raise ValueError("FCC saved page index is invalid")
    for index, page in enumerate(pages, 1):
        expected_file = f"pages/page-{index:06d}.json.gz"
        expected_address = page_address(state["dataset_id"], state["fields"], cursor, state["page_size"])
        if (page.get("file") != expected_file or page.get("start_cursor") != cursor
                or page.get("source_address") != expected_address
                or type(page.get("rows")) is not int or not 0 < page["rows"] <= state["page_size"]
                or page.get("end_cursor") in boundaries or not page.get("end_cursor")
                or not re.fullmatch(r"[0-9a-f]{64}", str(page.get("sha256", "")))):
            raise ValueError("FCC saved page sequence conflicts with its query or record counts")
        path = directory / expected_file
        if not path.is_file() or path.stat().st_size != page.get("bytes"):
            raise ValueError("FCC saved page is missing or changed in size")
        rows += page["rows"]
        cursor = page["end_cursor"]
        boundaries.add(cursor)
    if rows != state.get("rows") or rows > state["expected_rows"]:
        raise ValueError("FCC saved page totals disagree with acquisition state")
    return cursor, boundaries


def _fetch_profile(client, dataset_id, key):
    address = "https://opendata.fcc.gov/api/views/" + dataset_id
    body, receipt = client.request(address, key, max_bytes=2_000_000)
    decoded = decoded_response(body, receipt, maximum=4_000_000)
    profile = json.loads(decoded)
    fields, columns, identity = source_metadata(profile, dataset_id)
    return profile, decoded, receipt, fields, columns, identity


def _page_record(directory, state, index, cursor, client):
    address = page_address(state["dataset_id"], state["fields"], cursor, state["page_size"])
    relative = f"pages/page-{index:06d}.json.gz"
    path = directory / relative
    receipt_path = path.with_suffix(".receipt.json")
    cached = read_json(receipt_path)
    if cached:
        if (cached.get("source_address") != address or cached.get("start_cursor") != cursor
                or cached.get("metadata_identity") != state["metadata_identity"]
                or cached.get("file") != relative or not path.is_file()
                or path.stat().st_size != cached.get("bytes")):
            raise ValueError("FCC recovered page receipt conflicts with the active acquisition")
        return cached
    validation = {}
    def validate_response(decoded):
        validation["counts"] = validate_page(decoded, state["fields"], cursor, state["page_size"])
        validation["decoded_sha256"] = payload_sha256(decoded)
    body, response = client.request(address, f"page-{index:06d}", response_validator=validate_response)
    count, first, last = validation["counts"]
    if state["rows"] + count > state["expected_rows"]:
        raise ValueError("FCC API returned more records than the selected dataset count")
    # The publisher JSON bytes are retained. If the response was uncompressed,
    # only the storage encoding changes; no records or values are reserialized.
    stored = body if response.get("content_encoding") == "gzip" else gzip.compress(body, mtime=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_bytes(stored)
    os.replace(temporary, path)
    record = {"file": relative, "source_address": address, "rows": count, "bytes": len(stored),
              "sha256": payload_sha256(stored), "decoded_sha256": validation["decoded_sha256"],
              "start_cursor": cursor, "first_cursor": first, "end_cursor": last,
              "metadata_identity": state["metadata_identity"], "response": response,
              "storage_encoding": "gzip", "representation": "publisher API JSON response page"}
    save_json(receipt_path, record)
    return record


def download_pages(args, release):
    """Collect all records once, resuming at the first missing checkpoint."""
    dataset_id = release["id"]
    source_address = api_address(dataset_id)
    directory = Path(args.workspace) / "api-pages-v1"
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "partition-plan.json").exists():
        raise ValueError("FCC acquisition has a partition plan; resume its partition workflow instead of the sequential collector")
    state_path = directory / "state.json"
    state = read_json(state_path)
    if state:
        if (state.get("version") != VERSION or state.get("dataset_id") != dataset_id
                or state.get("source_address") != source_address
                or state.get("observation_date") != release["observation_date"]
                or state.get("bulk_export_address") != release["bulk_csv"]
                or type(state.get("page_size")) is not int or not 1 <= state["page_size"] <= PAGE_SIZE
                or type(state.get("expected_rows")) is not int or state["expected_rows"] <= 0):
            raise ValueError("FCC saved acquisition belongs to a different source or pagination specification")
        cursor, boundaries = _saved_pages(directory, state)
        if state.get("status") == "complete":
            if state["rows"] != state["expected_rows"] or not state.get("ended_utc"):
                raise ValueError("FCC complete acquisition has an incomplete row count")
            return directory, state
    client = RequestClient(directory)
    profile, profile_body, profile_receipt, fields, columns, identity = _fetch_profile(client, dataset_id, "metadata-start")
    if state:
        if identity != state["metadata_identity"] or fields != state["fields"]:
            raise ValueError("FCC source data or schema changed during acquisition; saved pages remain separate")
    else:
        count_address = source_address + "?" + urlencode({"$select": "count(*) as rows", "$limit": "1"})
        body, count_receipt = client.request(count_address, "record-count", max_bytes=1_000_000)
        result = json.loads(decoded_response(body, count_receipt, maximum=1_000_000))
        if (not isinstance(result, list) or len(result) != 1
                or not str(result[0].get("rows", "")).isdecimal() or int(result[0]["rows"]) <= 0):
            raise ValueError("FCC API count did not return a positive record total")
        (directory / "publisher-metadata.json").write_bytes(profile_body)
        save_json(directory / "publisher-metadata.receipt.json", profile_receipt)
        save_json(directory / "record-count.receipt.json", dict(count_receipt, source_address=count_address,
                                                               response=result))
        state = {"version": VERSION, "status": "collecting", "dataset_id": dataset_id,
                 "source_address": source_address, "bulk_export_address": release["bulk_csv"],
                 "observation_date": release["observation_date"], "title": release["title"],
                 "metadata_identity": identity, "fields": fields, "columns": columns,
                 "expected_rows": int(result[0]["rows"]), "rows": 0, "page_size": PAGE_SIZE,
                 "pages": [], "started_utc": now(), "representation": "publisher API JSON response pages",
                 "pagination": {"order": ":id ASC", "next_page": ":id > previous end_cursor",
                                "cursor_interpretation": "opaque Socrata row_identifier; server comparison"}}
        save_json(state_path, state)
        cursor, boundaries = None, set()
    completed_bytes = sum(page["bytes"] for page in state["pages"])
    workspace_bytes = sum(path.stat().st_size for path in Path(args.workspace).rglob("*") if path.is_file())
    overhead = max(0, workspace_bytes - completed_bytes)
    print(f"FCC {dataset_id}: resuming {state['rows']:,}/{state['expected_rows']:,} rows; "
          f"{len(state['pages'])} completed pages", flush=True)
    while state["rows"] < state["expected_rows"]:
        # Reserve room for the final unchanged page bundles. Historical failed
        # full exports stay intact; this downloader owns only api-pages-v1.
        if overhead + 2 * (completed_bytes + MAX_RESPONSE_BYTES) > WORKSPACE_LIMIT_BYTES:
            raise FCCPageTransportHold("FCC paginated transfer hold: workspace reserve reached; "
                                       "completed pages retained; increase space before resuming")
        if shutil.disk_usage(directory).free < FREE_RESERVE_BYTES + completed_bytes + 2 * MAX_RESPONSE_BYTES:
            raise FCCPageTransportHold("FCC paginated transfer hold: free-space reserve reached; "
                                       "completed pages retained")
        index = len(state["pages"]) + 1
        page = _page_record(directory, state, index, cursor, client)
        if page["end_cursor"] in boundaries or page["first_cursor"] in boundaries:
            raise ValueError("FCC API repeated a prior page boundary")
        if type(page.get("rows")) is not int or not 0 < page["rows"] <= state["page_size"]:
            raise ValueError("FCC recovered page has an invalid row count")
        if state["rows"] + page["rows"] > state["expected_rows"]:
            raise ValueError("FCC recovered pages exceed the selected record count")
        state["pages"].append(page)
        state["rows"] += page["rows"]
        state["updated_utc"] = now()
        save_json(state_path, state)
        cursor = page["end_cursor"]
        boundaries.add(cursor)
        completed_bytes += page["bytes"]
        print(f"FCC {dataset_id}: page {index} saved; {state['rows']:,}/{state['expected_rows']:,} rows "
              f"({100 * state['rows'] / state['expected_rows']:.1f}%)", flush=True)
    _, _, _, _, _, final_identity = _fetch_profile(client, dataset_id, "metadata-finish")
    if final_identity != state["metadata_identity"]:
        raise ValueError("FCC source data or schema changed before acquisition completed; pages remain preserved")
    count_address = source_address + "?" + urlencode({"$select": "count(*) as rows", "$limit": "1"})
    body, count_receipt = client.request(count_address, "record-count-finish", max_bytes=1_000_000)
    final_count = json.loads(decoded_response(body, count_receipt, maximum=1_000_000))
    save_json(directory / "record-count-finish.receipt.json", dict(count_receipt, source_address=count_address,
                                                                  response=final_count))
    if (not isinstance(final_count, list) or len(final_count) != 1
            or str(final_count[0].get("rows")) != str(state["expected_rows"])):
        raise ValueError("FCC final source count differs from its completed pages; saved pages remain preserved")
    state.update(status="complete", ended_utc=now(), final_count=state["expected_rows"])
    save_json(state_path, state)
    save_json(directory / "complete.json", state)
    return directory, state
