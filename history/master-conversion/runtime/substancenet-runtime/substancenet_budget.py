"""Durable API spending estimates for sequential and concurrent requests.

Standard model rates were verified on 2026-12-02 at:
https://developers.openai.com/api/docs/models/gpt-6.2-astra
https://developers.openai.com/api/docs/models/gpt-6.2-sol
https://developers.openai.com/api/docs/guides/prompt-caching

Explicit reservations prevent simultaneous calls from spending the same
remaining allowance. Reservations are estimates, not provider billing limits.
Calls made outside this supervisor are not included. Uncertain or orphaned
requests block new admission by default. The master gateway may explicitly
admit a bounded reserved request without settling existing liabilities.
Preserve the SQLite database across deployments.
"""

import datetime
from decimal import Decimal
import json
import math
import os
from pathlib import Path
import sqlite3
import threading
import uuid


MODEL_RATES = {
    "gpt-6.2-astra": {
        "input": Decimal("8"),
        "cached": Decimal("0.40"),
        "output": Decimal("40"),
    },
    "gpt-6.2-sol": {
        "input": Decimal("2"),
        "cached": Decimal("0.10"),
        "output": Decimal("10"),
    },
}
LONG_CONTEXT_THRESHOLD = 272000
TOKENS_PER_MILLION = Decimal("1000000")
CACHE_WRITE_30_MINUTES_MULTIPLIER = Decimal("1.25")
CACHE_WRITE_12_HOURS_MULTIPLIER = Decimal("2.5")
LONG_INPUT_MULTIPLIER = Decimal("2")
LONG_OUTPUT_MULTIPLIER = Decimal("1.5")
SCHEMA_VERSION = "1"
SQLITE_TIMEOUT_SECONDS = 30


class BudgetExceeded(RuntimeError):
    """The supervisor may not begin another paid request."""


def utc_now():
    """Return the current time in UTC with its offset."""
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def validated_amount(value, name, allow_zero=False):
    """Validate a finite monetary amount supplied by the operator."""
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a finite number.")
    amount = float(value)
    if not math.isfinite(amount) or amount < 0 or (amount == 0 and not allow_zero):
        qualifier = "nonnegative" if allow_zero else "positive"
        raise ValueError(f"{name} must be finite and {qualifier}.")
    return amount


def token_count(mapping, field, required=False):
    """Read an integer token count, retaining absent fields as unknown."""
    value = mapping.get(field)
    if value is None and not required:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"Invalid or missing usage field: {field}.")
    return value


def estimate_usage_cost(model, usage):
    """Price known token categories and conservatively price unknown inputs.

    Cache reads, cache writes, and ordinary input are disjoint categories.
    Missing cache metadata is charged at the higher 12-hour write rate; this
    deliberately overestimates usage from SDKs that omit newer billing fields.
    """
    if model not in MODEL_RATES:
        raise ValueError(f"No verified Standard pricing for model {model!r}.")
    if not isinstance(usage, dict):
        raise ValueError("Usage must be a dictionary with token counts.")
    input_tokens = token_count(usage, "input_tokens", required=True)
    output_tokens = token_count(usage, "output_tokens", required=True)
    input_details = usage.get("input_tokens_details")
    if input_details is None:
        input_details = {}
    if not isinstance(input_details, dict):
        raise ValueError("input_tokens_details must be a dictionary.")
    cached_tokens = token_count(input_details, "cached_tokens")
    total_write_tokens = token_count(input_details, "cache_write_tokens")
    write_details = input_details.get("cache_write_tokens_details")
    if write_details is None:
        write_details = {}
    if not isinstance(write_details, dict):
        raise ValueError("cache_write_tokens_details must be a dictionary.")
    write_30_minutes = token_count(write_details, "ttl_30m_tokens") or 0
    write_12_hours = token_count(write_details, "ttl_12h_tokens") or 0
    known_cached_tokens = cached_tokens if cached_tokens is not None else 0
    known_write_tokens = write_30_minutes + write_12_hours

    if total_write_tokens is not None and known_write_tokens > total_write_tokens:
        raise ValueError("Cache-write lifetime counts exceed total cache writes.")
    known_total_write_tokens = (
        total_write_tokens if total_write_tokens is not None else known_write_tokens
    )
    if known_cached_tokens + known_total_write_tokens > input_tokens:
        raise ValueError("Cache token counts exceed total input tokens.")

    # Ordinary input is known only when both cache totals are explicitly given.
    ordinary_tokens = 0
    if cached_tokens is not None and total_write_tokens is not None:
        ordinary_tokens = input_tokens - cached_tokens - total_write_tokens
    unknown_input_tokens = (
        input_tokens - known_cached_tokens - known_write_tokens - ordinary_tokens
    )
    rates = MODEL_RATES[model]
    input_multiplier = Decimal("1")
    output_multiplier = Decimal("1")
    if input_tokens > LONG_CONTEXT_THRESHOLD:
        input_multiplier = LONG_INPUT_MULTIPLIER
        output_multiplier = LONG_OUTPUT_MULTIPLIER
    input_charge = (
        Decimal(ordinary_tokens) * rates["input"]
        + Decimal(known_cached_tokens) * rates["cached"]
        + Decimal(write_30_minutes) * rates["input"] * CACHE_WRITE_30_MINUTES_MULTIPLIER
        + Decimal(write_12_hours + unknown_input_tokens)
        * rates["input"]
        * CACHE_WRITE_12_HOURS_MULTIPLIER
    ) * input_multiplier
    output_charge = Decimal(output_tokens) * rates["output"] * output_multiplier
    return float((input_charge + output_charge) / TOKENS_PER_MILLION)


class BudgetLedger:
    """Share one durable ledger across threads in one supervisor instance.

    Concurrent requests must supply positive conservative reservations. Calls
    without a reservation preserve sequential admission. Other ledger instances
    treat pending requests as orphaned; concurrent processes are not supported.
    """

    def __init__(
        self, path, repository_identity, run_id, run_budget_usd, project_budget_usd
    ):
        """Open a private SQLite ledger bound to one repository identity."""
        self.path = Path(path).resolve()
        self.run_budget_usd = validated_amount(run_budget_usd, "Run budget")
        self.project_budget_usd = validated_amount(project_budget_usd, "Project budget")
        if not isinstance(repository_identity, str) or not repository_identity.strip():
            raise ValueError("Repository identity must be a nonempty string.")
        if not isinstance(run_id, str) or not run_id.strip():
            raise ValueError("Run identifier must be a nonempty string.")
        self.repository_identity = repository_identity
        self.run_id = run_id
        self._lock = threading.RLock()
        self._active_request_ids = set()
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Creation through os.open avoids an initially world-readable database.
        descriptor = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        os.close(descriptor)
        self.path.chmod(0o600)
        with self._lock:
            self.connection = sqlite3.connect(
                self.path,
                timeout=SQLITE_TIMEOUT_SECONDS,
                isolation_level=None,
                check_same_thread=False,
            )
            self.connection.row_factory = sqlite3.Row
            self.connection.execute("PRAGMA journal_mode = DELETE")
            self.connection.execute("PRAGMA synchronous = FULL")
            self.connection.execute("BEGIN IMMEDIATE")
            try:
                self.connection.execute(
                    "CREATE TABLE IF NOT EXISTS metadata (name TEXT PRIMARY KEY, value TEXT NOT NULL)"
                )
                for name, value in (
                    ("schema_version", SCHEMA_VERSION),
                    ("repository_identity", repository_identity),
                ):
                    row = self.connection.execute(
                        "SELECT value FROM metadata WHERE name = ?", (name,)
                    ).fetchone()
                    if row is None:
                        self.connection.execute(
                            "INSERT INTO metadata (name, value) VALUES (?, ?)", (name, value)
                        )
                    elif row["value"] != value:
                        raise ValueError(f"Spending ledger {name} does not match this run.")
                self.connection.execute(
                    """CREATE TABLE IF NOT EXISTS requests (
                        request_id TEXT PRIMARY KEY,
                        run_id TEXT NOT NULL,
                        model TEXT NOT NULL,
                        role TEXT NOT NULL,
                        state TEXT NOT NULL CHECK (state IN ('pending', 'completed', 'rejected', 'reconciled')),
                        started_utc TEXT NOT NULL,
                        finished_utc TEXT,
                        response_id TEXT,
                        charge_usd REAL CHECK (charge_usd >= 0),
                        usage_json TEXT,
                        reservation_usd REAL CHECK (reservation_usd >= 0)
                    )"""
                )
                column_rows = self.connection.execute("PRAGMA table_info(requests)").fetchall()
                columns = {row["name"] for row in column_rows}
                if "reservation_usd" not in columns:
                    # This additive migration remains readable by version-1
                    # sequential supervisors. Existing charges stay unchanged.
                    self.connection.execute(
                        "ALTER TABLE requests ADD COLUMN reservation_usd REAL CHECK (reservation_usd >= 0)"
                    )
                self.connection.execute("COMMIT")
            except BaseException:
                self.connection.execute("ROLLBACK")
                self.connection.close()
                raise

    def totals(self):
        """Return settled charges, pending reservations, and available allowance."""
        with self._lock:
            row = self.connection.execute(
                """SELECT
                    COALESCE(SUM(charge_usd), 0) AS project_usd,
                    COALESCE(SUM(CASE WHEN run_id = ? THEN charge_usd ELSE 0 END), 0) AS run_usd,
                    COALESCE(SUM(CASE WHEN state = 'pending' THEN reservation_usd ELSE 0 END), 0)
                        AS project_reserved_usd,
                    COALESCE(SUM(CASE WHEN run_id = ? AND state = 'pending'
                        THEN reservation_usd ELSE 0 END), 0) AS run_reserved_usd
                FROM requests""",
                (self.run_id, self.run_id),
            ).fetchone()
            run_usd = float(row["run_usd"])
            project_usd = float(row["project_usd"])
            run_reserved_usd = float(row["run_reserved_usd"])
            project_reserved_usd = float(row["project_reserved_usd"])
            remaining_usd = min(
                self.run_budget_usd - run_usd - run_reserved_usd,
                self.project_budget_usd - project_usd - project_reserved_usd,
            )
            return {
                "run_usd": run_usd,
                "project_usd": project_usd,
                "remaining_usd": remaining_usd,
                "run_reserved_usd": run_reserved_usd,
                "project_reserved_usd": project_reserved_usd,
            }

    def pending_requests(self):
        """List pending requests and identify active calls owned by this instance."""
        with self._lock:
            rows = self.connection.execute(
                """SELECT request_id, run_id, model, role, started_utc, reservation_usd
                FROM requests WHERE state = 'pending' ORDER BY started_utc, request_id"""
            ).fetchall()
            requests = []
            for row in rows:
                request = dict(row)
                request["active"] = request["request_id"] in self._active_request_ids
                requests.append(request)
            return requests

    def check_available(self, *, unresolved_exposure_limit_usd=None,
                        uncertain_request_ids=(), new_reservation_usd=None):
        """Preserve strict default admission; allow explicit bounded recovery.

        The pending rows remain authoritative, including orphaned rows absent
        from the caller's recovery journal. Count each uncertain request once.
        A nonzero recovery exposure does not permit unreserved submissions.
        """
        with self._lock:
            pending = self.pending_requests()
            uncertain_ids = set(uncertain_request_ids)
            uncertain = [request for request in pending
                         if not request["active"] or request["request_id"] in uncertain_ids]
            if uncertain:
                identifiers = ", ".join(request["request_id"] for request in uncertain)
                if unresolved_exposure_limit_usd is None:
                    raise BudgetExceeded(
                        "API charge remains unknown. Reconcile pending request(s) before "
                        f"starting another call: {identifiers}"
                    )
                limit = validated_amount(unresolved_exposure_limit_usd, "Unresolved exposure limit")
                if any(not isinstance(request["reservation_usd"], (float, int))
                       or not math.isfinite(request["reservation_usd"])
                       or request["reservation_usd"] <= 0 for request in uncertain):
                    raise BudgetExceeded("Unknown or invalid reservation for uncertain request(s): " + identifiers)
                if new_reservation_usd is None:
                    raise BudgetExceeded("Bounded recovery requires a new positive reservation.")
                proposed = validated_amount(new_reservation_usd, "Request reservation")
                exposure = sum(request["reservation_usd"] for request in uncertain)
                if exposure + proposed > limit:
                    raise BudgetExceeded(
                        f"Unresolved exposure ${exposure:.6f} plus new reservation ${proposed:.6f} "
                        f"exceeds recovery limit ${limit:.6f}. Pending liabilities retained."
                    )
            unreserved = [request for request in pending if request["reservation_usd"] is None]
            if unreserved:
                raise BudgetExceeded(
                    "A sequential request is still pending. Settle its charge before another call."
                )
            totals = self.totals()
            if totals["remaining_usd"] <= 0:
                raise BudgetExceeded(
                    f"Estimated spending cap reached or reserved: run ${totals['run_usd']:.4f}; "
                    f"project ${totals['project_usd']:.4f}; "
                    f"pending reservations ${totals['project_reserved_usd']:.4f}."
                )

    def start_request(self, model, role, reservation_usd=None, *,
                      unresolved_exposure_limit_usd=None, uncertain_request_ids=()):
        """Atomically reserve allowance and record a request before sending it.

        A positive reservation enables concurrent admission. Omit it to retain
        sequential behavior. The caller supplies a conservative cost bound for
        the complete request, including any retained conversation context.
        """
        if model not in MODEL_RATES:
            raise ValueError(f"No verified Standard pricing for model {model!r}.")
        if not isinstance(role, str) or not role.strip():
            raise ValueError("Request role must be a nonempty string.")
        if reservation_usd is not None:
            reservation_usd = validated_amount(reservation_usd, "Request reservation")
        request_id = uuid.uuid4().hex
        with self._lock:
            self.connection.execute("BEGIN IMMEDIATE")
            try:
                if unresolved_exposure_limit_usd is None:
                    # Preserve the existing strict path and census subclass policy.
                    self.check_available()
                else:
                    self.check_available(
                        unresolved_exposure_limit_usd=unresolved_exposure_limit_usd,
                        uncertain_request_ids=uncertain_request_ids,
                        new_reservation_usd=reservation_usd,
                    )
                if reservation_usd is None and self.pending_requests():
                    raise BudgetExceeded(
                        "An unreserved request requires all earlier requests to be settled."
                    )
                totals = self.totals()
                if reservation_usd is not None and reservation_usd > totals["remaining_usd"]:
                    raise BudgetExceeded(
                        f"Request reservation ${reservation_usd:.6f} exceeds the "
                        f"remaining allowance ${totals['remaining_usd']:.6f}."
                    )
                self.connection.execute(
                    """INSERT INTO requests
                    (request_id, run_id, model, role, state, started_utc, reservation_usd)
                    VALUES (?, ?, ?, ?, 'pending', ?, ?)""",
                    (request_id, self.run_id, model, role, utc_now(), reservation_usd),
                )
                self.connection.execute("COMMIT")
                self._active_request_ids.add(request_id)
            except BaseException:
                if self.connection.in_transaction:
                    self.connection.execute("ROLLBACK")
                raise
        return request_id

    def _pending_request(self, request_id):
        """Require exactly one still-pending request before settling its cost."""
        with self._lock:
            row = self.connection.execute(
                "SELECT * FROM requests WHERE request_id = ?", (request_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"Unknown request identifier: {request_id}.")
            if row["state"] != "pending":
                raise ValueError(f"Request {request_id} has already been settled.")
            return row

    def mark_request_uncertain(self, request_id):
        """Block new admissions after a timeout or another unknown API outcome.

        The durable pending row and its reservation remain. This method is
        idempotent for already settled requests, whose charges stay unchanged.
        """
        with self._lock:
            row = self.connection.execute(
                "SELECT state FROM requests WHERE request_id = ?", (request_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"Unknown request identifier: {request_id}.")
            self._active_request_ids.discard(request_id)

    def _settle_request(self, request_id, state, charge_usd, response_id=None, usage=None):
        """Commit one final charge, rejecting duplicate or unknown settlements."""
        with self._lock:
            self.connection.execute("BEGIN IMMEDIATE")
            try:
                self._pending_request(request_id)
                usage_json = json.dumps(usage, sort_keys=True) if usage is not None else None
                self.connection.execute(
                    """UPDATE requests SET state = ?, finished_utc = ?, response_id = ?,
                        charge_usd = ?, usage_json = ? WHERE request_id = ?""",
                    (state, utc_now(), response_id, charge_usd, usage_json, request_id),
                )
                self.connection.execute("COMMIT")
                self._active_request_ids.discard(request_id)
            except BaseException:
                if self.connection.in_transaction:
                    self.connection.execute("ROLLBACK")
                raise

    def finish_request(self, request_id, usage, response_id):
        """Settle a successful response, including billed incomplete responses."""
        with self._lock:
            row = self._pending_request(request_id)
            if not isinstance(response_id, str) or not response_id:
                raise ValueError("Response identifier must be a nonempty string.")
            charge_usd = estimate_usage_cost(row["model"], usage)
            # Record the true estimate even if it exceeds the admission bound.
            self._settle_request(request_id, "completed", charge_usd, response_id, usage)
            return charge_usd

    def reject_request(self, request_id):
        """Record a confirmed server rejection that incurred no model usage."""
        self._settle_request(request_id, "rejected", 0.0)

    def reconcile_request(self, request_id, charge_usd):
        """Record a human-supplied charge for an earlier uncertain request."""
        charge_usd = validated_amount(charge_usd, "Reconciled charge", allow_zero=True)
        self._settle_request(request_id, "reconciled", charge_usd)

    def close(self):
        """Close the ledger after all completed transactions are durable."""
        with self._lock:
            self.connection.close()
            self._active_request_ids.clear()
