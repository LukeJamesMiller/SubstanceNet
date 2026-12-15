"""Retain verified orphan reservations while admitting bounded census repairs.

Earlier requests stay pending, with their original reservation and unknown
charge unchanged. Only the census's known bounded development producer can be
covered. All reservations still reduce the base ledger's remaining allowance.
"""
from __future__ import annotations

import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import tempfile

from substancenet_budget import BudgetExceeded, BudgetLedger


CENSUS_RUN_ID = re.compile(r"\d{8}T\d{6}Z-census-[0-9a-f]{8}\Z")
REQUEST_ID = re.compile(r"[0-9a-f]{32}\Z")
PRODUCER = "substancenet_execution_agent.DevelopmentWorker._request"
REQUEST_FIELDS = ("request_id", "run_id", "model", "role", "state", "started_utc", "reservation_usd")


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Missing timestamp")
    result = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Timestamp has no timezone")
    return result


def _positive_amount(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) and value > 0


def _atomic_receipt(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(prefix=".recovery-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


class CensusRecoveryLedger(BudgetLedger):
    """A census-only admission policy; no pending row is settled or altered."""

    def __init__(self, state_directory, repository_identity, run_id, run_budget_usd,
                 project_budget_usd, *, supervisor_lock):
        self.state_directory = Path(state_directory).resolve()
        self.supervisor_lock = supervisor_lock
        self.run_id = str(run_id)
        self._provenance_cache = {}
        self._issued_request_ids = set()
        self._returned_interruptions = {}
        reason, _ = self._lock_evidence()
        if reason:
            raise BudgetExceeded(reason)
        super().__init__(self.state_directory / "spending.sqlite3", repository_identity,
                         run_id, run_budget_usd, project_budget_usd)

    def start_request(self, *args, **kwargs):
        identifier = super().start_request(*args, **kwargs)
        self._issued_request_ids.add(identifier)
        return identifier

    def retain_interrupted_request(self, request_id, reason):
        """Cover a returned/raised owned call without guessing its eventual charge.

        The caller invokes this only after the SDK call returned or raised. A
        matching api_error event and this ledger's issuance record are required;
        an arbitrary current-run pending row cannot be admitted by this method.
        """
        with self._lock:
            lock_failure, _ = self._lock_evidence()
            if lock_failure:
                raise BudgetExceeded(lock_failure)
            row = self.connection.execute("SELECT * FROM requests WHERE request_id=?", (request_id,)).fetchone()
            request = dict(row) if row is not None else {}
            if (request_id not in self._issued_request_ids or request_id in self._active_request_ids
                    or request.get("run_id") != self.run_id or request.get("state") != "pending"
                    or request.get("model") != "gpt-6.2-sol" or request.get("role") != "development_worker"
                    or not _positive_amount(request.get("reservation_usd"))
                    or any(request.get(name) is not None for name in ("charge_usd", "finished_utc", "response_id", "usage_json"))):
                raise BudgetExceeded("Only a returned, positively reserved request issued by this census ledger can be retained.")
            path = self.state_directory / "census" / (self.run_id + ".jsonl")
            if path.is_symlink() or not path.is_file():
                raise BudgetExceeded("The owned interrupted request has no ordinary census event log.")
            starts, errors = [], []
            with path.open("rb") as stream:
                for line in stream:
                    try:
                        event = json.loads(line)
                    except (ValueError, UnicodeDecodeError):
                        continue
                    if event.get("request_id") == request_id:
                        if event.get("event") == "api_start":
                            starts.append(event)
                        elif event.get("event") == "api_error":
                            errors.append(event)
            if (len(starts) != 1 or len(errors) != 1
                    or starts[0].get("model") != request["model"] or starts[0].get("role") != request["role"]
                    or starts[0].get("reservation_usd") != request["reservation_usd"]
                    or not _timestamp(request["started_utc"]) <= _timestamp(starts[0].get("time")) <= _timestamp(errors[0].get("time"))):
                raise BudgetExceeded("The interrupted request's start/error evidence does not match its retained reservation.")
            original = {name: request[name] for name in REQUEST_FIELDS}
            receipt = self.state_directory / "census/request-interruptions" / (request_id + ".json")
            _atomic_receipt(receipt, {"version": 1, "kind": "covered_returned_interruption", "request": original,
                "api_start": starts[0], "api_error": errors[0], "verified_by_run": self.run_id,
                "actual_charge": "unknown; full original reservation remains charged against run and project allowance",
                "reason": str(reason)[:4000]})
            self._returned_interruptions[request_id] = (original, str(receipt))
            return str(receipt)

    def _lock_evidence(self):
        """Verify the live descriptor and run identity without releasing its lock."""
        try:
            if not CENSUS_RUN_ID.fullmatch(self.run_id):
                raise ValueError("The current run is not a census run")
            path = self.state_directory / "supervisor.lock"
            descriptor = self.supervisor_lock.fileno()
            opened, current = os.fstat(descriptor), path.stat()
            if (not stat.S_ISREG(opened.st_mode) or path.is_symlink()
                    or (opened.st_dev, opened.st_ino) != (current.st_dev, current.st_ino)):
                raise ValueError("The supplied descriptor is not the shared supervisor lock")
            with path.open("rb") as independent:
                try:
                    fcntl.flock(independent, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    pass
                else:
                    fcntl.flock(independent, fcntl.LOCK_UN)
                    raise ValueError("The shared supervisor lock is not already held")
            # This succeeds for the supplied owning open-file description, and
            # fails when another process/description owns the conflicting lock.
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            active = json.loads((self.state_directory / "execution/active.json").read_text())
            if (active.get("run_id") != self.run_id or active.get("pid") != os.getpid()
                    or active.get("phase") != "census"):
                raise ValueError("The active census identity does not match this process and run")
            _timestamp(active.get("started_utc"))
            return None, active
        except (AttributeError, OSError, ValueError, TypeError) as error:
            return "Census request recovery cannot verify the current supervisor lock: " + str(error), {}

    def _provenance(self, request, active):
        identifier, prior_run = request["request_id"], request["run_id"]
        if not isinstance(identifier, str) or not REQUEST_ID.fullmatch(identifier):
            return None, "The request identifier is not from the known development producer"
        if prior_run == self.run_id:
            return None, "A current-run pending request is not an earlier-run orphan"
        if not isinstance(prior_run, str) or not CENSUS_RUN_ID.fullmatch(prior_run):
            return None, "The pending request is not from an identified prior census run"
        if request["model"] != "gpt-6.2-sol" or request["role"] != "development_worker":
            return None, "The pending request is not from the known bounded census development producer"
        if not _positive_amount(request["reservation_usd"]):
            return None, "The original request has no positive finite reservation"
        if any(request.get(name) is not None for name in ("charge_usd", "finished_utc", "response_id", "usage_json")):
            return None, "The pending row contains settlement evidence that requires explicit reconciliation"
        try:
            started = _timestamp(request["started_utc"])
            current_started = _timestamp(active["started_utc"])
            prior_started = datetime.datetime.strptime(prior_run[:16], "%Y%m%dT%H%M%SZ").replace(tzinfo=datetime.timezone.utc)
            if not prior_started <= started < current_started:
                return None, "The pending request timestamp does not precede this census launch"
            path = self.state_directory / "census" / (prior_run + ".jsonl")
            if path.is_symlink() or not path.is_file():
                return None, "The originating census event log is unavailable or is a symbolic link"
            properties = path.stat()
            cache_key = (identifier, prior_run, request["model"], request["role"], request["reservation_usd"],
                         request["started_utc"], active["started_utc"], properties.st_dev, properties.st_ino,
                         properties.st_size, properties.st_mtime_ns)
            cached = self._provenance_cache.get(cache_key)
            if cached is not None:
                return cached
            starts, contradiction = [], None
            with path.open("rb") as stream:
                for number, line in enumerate(stream, 1):
                    try:
                        event = json.loads(line)
                    except (ValueError, UnicodeDecodeError):
                        # A crash may leave an unrelated final log line partial.
                        continue
                    if not isinstance(event, dict) or event.get("request_id") != identifier:
                        continue
                    if event.get("event") == "api_start":
                        starts.append((number, hashlib.sha256(line).hexdigest(), event))
                    if event.get("event") == "api_finish":
                        cost = event.get("cost_usd")
                        if (not isinstance(cost, (int, float)) or isinstance(cost, bool)
                                or not math.isfinite(cost) or cost < 0 or cost > request["reservation_usd"]):
                            contradiction = "Saved completion cost is missing, invalid, or greater than the original reservation"
            if contradiction:
                result = None, contradiction
            elif len(starts) != 1:
                result = None, "The originating log must contain exactly one matching api_start event"
            else:
                number, digest, event = starts[0]
                if (event.get("model") != request["model"] or event.get("role") != request["role"]
                        or not _positive_amount(event.get("reservation_usd"))
                        or event["reservation_usd"] != request["reservation_usd"]
                        or event.get("run_id", prior_run) != prior_run
                        or not started <= _timestamp(event.get("time")) < current_started):
                    result = None, "The api_start model, role, reservation, run or timestamp does not match the pending row"
                else:
                    result = {"producer": PRODUCER, "run_log": str(path), "api_start_line": number,
                              "api_start_sha256": digest, "api_start_utc": event["time"]}, None
            self._provenance_cache[cache_key] = result
            return result
        except (OSError, ValueError, TypeError, OverflowError) as error:
            return None, "Cannot verify the originating request evidence: " + str(error)

    def _retain_audit_receipt(self, request, provenance):
        path = self.state_directory / "census/request-recovery" / (request["request_id"] + ".json")
        original = {name: request[name] for name in REQUEST_FIELDS}
        if path.exists():
            previous = json.loads(path.read_text())
            if (path.is_symlink() or previous.get("version") != 1
                    or previous.get("request") != original or previous.get("provenance") != provenance):
                raise ValueError("The existing recovery receipt conflicts with the retained request evidence")
        else:
            _atomic_receipt(path, {
                "version": 1, "kind": "covered_orphan_reservation", "request": original,
                "provenance": provenance, "verified_by_run": self.run_id,
                "verified_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "actual_charge": "unknown; no actual usage or charge is asserted",
                "accounting": "Original request remains pending; its full original reservation remains subtracted from the project allowance.",
            })
        return str(path)

    def _pending_assessment(self):
        reason, active = self._lock_evidence()
        rows = self.connection.execute("SELECT * FROM requests WHERE state='pending' ORDER BY started_utc, request_id").fetchall()
        details = []
        for row in rows:
            request = dict(row)
            detail = {name: request[name] for name in REQUEST_FIELDS}
            if reason:
                disposition, message = "blocking", reason
            elif request["request_id"] in self._active_request_ids and request["run_id"] == self.run_id:
                disposition = "active" if _positive_amount(request["reservation_usd"]) else "blocking"
                message = ("A live bounded request is owned by this ledger instance" if disposition == "active"
                           else "An unreserved sequential request remains pending")
            elif request["request_id"] in self._returned_interruptions:
                original, receipt = self._returned_interruptions[request["request_id"]]
                if original == {name: request[name] for name in REQUEST_FIELDS}:
                    disposition = "covered_interrupted"
                    message = "The owned SDK call returned; actual charge remains unknown and its full original reservation is retained."
                    detail["recovery_receipt"] = receipt
                else:
                    disposition, message = "blocking", "The retained interruption no longer matches its original reservation."
            else:
                provenance, message = self._provenance(request, active)
                disposition = "blocking"
                if provenance is not None:
                    try:
                        detail["recovery_receipt"] = self._retain_audit_receipt(request, provenance)
                        disposition = "covered_orphan"
                        message = "Actual charge unknown; the full original pending reservation is retained against the project allowance"
                    except (OSError, ValueError, TypeError) as error:
                        message = "Cannot preserve request recovery evidence: " + str(error)
            detail.update(disposition=disposition, reason=message)
            details.append(detail)
        return details, reason

    def recovery_summary(self):
        with self._lock:
            totals = super().totals()
            details, lock_failure = self._pending_assessment()
            covered = [item for item in details if item["disposition"] == "covered_orphan"]
            interrupted = [item for item in details if item["disposition"] == "covered_interrupted"]
            blocking = [item for item in details if item["disposition"] == "blocking"]
            return {**totals, "pending_requests": len(details),
                    "covered_orphan_requests": len(covered), "blocking_pending_requests": len(blocking),
                    "covered_interrupted_requests": len(interrupted),
                    "covered_interrupted_reserved_usd": sum(item["reservation_usd"] for item in interrupted),
                    "unresolved_requests": len(blocking),
                    "active_pending_requests": sum(item["disposition"] == "active" for item in details),
                    "covered_orphan_reserved_usd": sum(item["reservation_usd"] for item in covered),
                    "pending_request_details": details, "recovery_lock_verified": lock_failure is None,
                    "recovery_state": "held" if blocking or lock_failure else "covered_orphans" if covered else "ready",
                    "recovery_message": lock_failure or (
                        "Uncovered pending request(s): " + ", ".join(item["request_id"] for item in blocking) if blocking else
                        f"{len(covered)} earlier request reservations retained; actual charges remain unknown." if covered else
                        "No uncovered pending model requests.")}

    def totals(self):
        return self.recovery_summary()

    def check_available(self):
        with self._lock:
            details, lock_failure = self._pending_assessment()
            if lock_failure:
                raise BudgetExceeded(lock_failure)
            blocking = [item for item in details if item["disposition"] == "blocking"]
            if blocking:
                raise BudgetExceeded("API charge remains unknown for uncovered request(s): " + "; ".join(
                    item["request_id"] + " (run " + item["run_id"] + "): " + item["reason"] for item in blocking))
            totals = super().totals()
            if totals["remaining_usd"] <= 0:
                raise BudgetExceeded(
                    f"Estimated spending cap reached or reserved: run ${totals['run_usd']:.4f}; "
                    f"project ${totals['project_usd']:.4f}; pending reservations ${totals['project_reserved_usd']:.4f}.")
