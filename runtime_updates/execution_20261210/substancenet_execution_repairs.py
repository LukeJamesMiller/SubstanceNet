"""Bounded, persistent selection of shared executable failures for repair."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from substancenet_execution_agent import REQUEST_PROTOCOL_VERSION, is_legacy_async_serialization_failure
from substancenet_execution_state import atomic_json, redact


MAX_CONTEXT_BYTES = 30_000
MAX_SUPERSEDED_ATTEMPTS = 4
EXCEPTION_LINE = re.compile(r"^(?:[\w.]*?(?:Error|Exception)|SystemExit):\s*")
NETWORK_HOLD = re.compile(
    r"\bHTTP(?:Error|/[\d.]+)?(?:\s+(?:error|status|response))?\s*[:=]?\s*(?:401|403|408|429|500|502|503|504)\b"
    r"|\b(?:401|403|408|429|500|502|503|504)\s+(?:Client|Server|HTTP)\s+Error\b"
    r"|\b(?:ConnectionError|ConnectionResetError|ConnectionAbortedError|ConnectTimeout|ReadTimeout|URLError|SSLError):"
    r"|\bFCC curl exit\s+(?:5|6|7|18|28|52|55|56|92)\s*,\s*HTTP\b"
    r"|\bcurl:\s*\((?:5|6|7|18|28|52|55|56|92)\)(?=\s|$)"
    r"|\bcurl:\s*\(22\)\s+The requested URL returned error:\s*(?:401|403|408|429|500|502|503|504)\b"
    r"|\bFCC paginated transfer hold\s*:"
    r"|\b(?:rate[- ]limit(?:ed|ing)?|too many requests|access denied|forbidden)\b"
    r"|\bcooldown(?:\s+(?:active|until|remaining|for|in effect)|\s*:\s*\d)"
    r"|\bretry-after\s*[:=]?\s*\d"
    r"|\b(?:transport receipts|changed access route)\b",
    re.I,
)
PARSER_EXCEPTION = re.compile(r"^(?:Source task failed:\s*)?(?:[\w.]*\.)?(?:ValueError|TypeError|KeyError|IndexError|ParserError|JSONDecodeError|Unicode\w*Error|AssertionError|PermissionError):")
HTTP_HOLD = re.compile(r"\bHTTP(?:Error|/[\d.]+)?(?:\s+(?:error|status|response))?\s*[:=]?\s*(?:401|403|408|429|500|502|503|504)\b", re.I)
WONDER_RECOVERY_HOLD = re.compile(
    r"\b(?:prior WONDER attempt remains unresolved|unresolved (?:prior )?WONDER attempt)\b"
    r"|\bWONDER recovery hold\s*:", re.I,
)
D77_JOB_IDENTIFIER = re.compile(r"\bD77-\d{4}-[a-z0-9-]+-(?:annual|monthly)-\d{2}\b", re.I)
D77_DIAGNOSTIC_JOB = "D77-<job>"
D77_VALIDATION = re.compile(r"\bD77 validation \[[^\]\r\n]{1,80}\]:", re.I)
FCC_TIMEOUT_RECOVERY = re.compile(
    r"^(?:[\w.]*\.)?FCCPageTimeoutError:\s*FCC timeout recovery exhausted:", re.I,
)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _command_family(task):
    """Separate code/action from batch arguments without reading source or data."""
    arguments = task.get("argv", [])
    if not arguments:
        return ("", str(task.get("revision", "1"))), ""
    reference, following = str(arguments[0]), 1
    if "-m" in arguments:
        index = arguments.index("-m")
        if index + 1 < len(arguments):
            reference, following = "module:" + arguments[index + 1], index + 2
    elif "-c" in arguments:
        index = arguments.index("-c")
        if index + 1 < len(arguments):
            reference = Path(arguments[0]).name + " inline:" + _digest(arguments[index + 1])[:20]
            following = len(arguments)
    else:
        for index, argument in enumerate(arguments):
            if argument.endswith(".py"):
                reference, following = argument, index + 1
                break
    action = arguments[following] if following < len(arguments) else ""
    if not re.fullmatch(r"[A-Za-z][A-Za-z_-]{0,60}", action):
        action = ""
    identity = reference.replace("{repo}/", "")
    for marker in ("/collectors/", "/adapters/"):
        if marker in identity:
            identity = marker[1:] + identity.split(marker, 1)[1]
            break
    revision = str(task.get("revision", "1"))
    return ((identity, action), revision), (reference + (" " + action if action else ""))[:1000]


def _stable_diagnostic(failure, normalize_job_identifiers=True):
    message = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", redact(failure.get("message", ""))[-8000:])
    lines = [line.strip() for line in message.splitlines() if line.strip()]
    exceptions = [line for line in lines if EXCEPTION_LINE.match(line)]
    diagnostic = exceptions[-1] if exceptions else lines[-1] if lines else "Command failed without a diagnostic."
    identifier = failure.get("id")
    if identifier:
        diagnostic = diagnostic.replace(str(identifier), "<task>")
    diagnostic = re.sub(r"https?://\S+", "<url>", diagnostic)
    diagnostic = re.sub(r"(?<!\w)/(?:[^\s\"'<>:,;]+/?)+", "<path>", diagnostic)
    diagnostic = re.sub(r"\b[\w./-]+\.(?:log|tsv|csv|parquet|json|zip|xlsx)\b", "<file>", diagnostic)
    diagnostic = re.sub(r"\bcounty\s*=\s*\d{5}\b", "county=<county>", diagnostic, flags=re.I)
    diagnostic = re.sub(r"\bmonth\s*=\s*\d{4}-\d{2}\b", "month=<month>", diagnostic, flags=re.I)
    diagnostic = re.sub(r"\b\d{4}-\d{2}-\d{2}(?:[T ][\d:.]+(?:Z|[+-]\d{2}:?\d{2})?)?\b", "<time>", diagnostic)
    diagnostic = re.sub(r"\b\d{2}:\d{2}:\d{2}(?:\.\d+)?\b", "<time>", diagnostic)
    diagnostic = re.sub(r"\b(attempts?|line|row|record|offset|batch|job)[- _:=#]*\d+\b", r"\1 <number>", diagnostic, flags=re.I)
    diagnostic = re.sub(r"\b0x[0-9a-fA-F]+\b", "<address>", diagnostic)
    if FCC_TIMEOUT_RECOVERY.match(diagnostic):
        # A bounded timeout recovery is an actionable failure. Its page
        # number must not create a separate model repair for every sibling.
        diagnostic = re.sub(r"\bpage-\d+\b", "page-<number>", diagnostic, flags=re.I)
    if normalize_job_identifiers:
        diagnostic = D77_JOB_IDENTIFIER.sub(D77_DIAGNOSTIC_JOB, diagnostic)
    return re.sub(r"\s+", " ", diagnostic).strip()[:1200]


class RepairPolicy:
    """Reserve at most a few new cause/revision packets before any model call."""

    def __init__(self, state_directory, run_id, logger, retry_development=False, max_packets=3):
        if type(max_packets) is not int or not 0 <= max_packets <= 3:
            raise ValueError("Repair packets must be between zero and three per run.")
        self.path = Path(state_directory) / "execution" / "repair_attempts.json"
        self.run_id, self.logger = str(run_id), logger
        self.retry_development, self.max_packets = bool(retry_development), max_packets
        self.attempts, self.cache_error = {}, None
        self.held_failures = self.unchanged_failures = 0
        self.state, self.message = "ready", "No repair packet has been selected."
        try:
            document = json.loads(self.path.read_text())
            attempts = document["attempts"]
            if document.get("version") != 1 or not isinstance(attempts, dict) or any(
                not re.fullmatch(r"[0-9a-f]{64}", key) or not isinstance(record, dict)
                or not all(isinstance(record.get(field), str) for field in ("identifier", "run_id", "state"))
                or ("request_protocol" in record and not isinstance(record["request_protocol"], str))
                or not isinstance(record.get("superseded_attempts", []), list)
                or len(record.get("superseded_attempts", [])) > MAX_SUPERSEDED_ATTEMPTS
                or any(not isinstance(previous, dict) or not all(isinstance(previous.get(field), str)
                       for field in ("identifier", "run_id", "state"))
                       for previous in record.get("superseded_attempts", []))
                for key, record in attempts.items()
            ):
                raise ValueError("Invalid repair attempt cache.")
            self.attempts = attempts
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError):
            self.cache_error = "Repair attempt history is unreadable; automatic repair is held to avoid duplicate model calls."
            self.state, self.message = "held", self.cache_error
        self.packets_started = len({previous["identifier"] for record in self.attempts.values()
                                    for previous in [record, *record.get("superseded_attempts", [])]
                                    if previous["run_id"] == self.run_id})

    def _save(self, attempts):
        try:
            atomic_json(self.path, {"version": 1, "attempts": attempts})
        except (OSError, ValueError) as error:
            self.cache_error = "Repair attempt history could not be saved; automatic repair is held: " + redact(error)[:300]
            self._status("held", self.cache_error)
            return False
        self.attempts = attempts
        return True

    def _status(self, state, message):
        changed = (self.state, self.message) != (state, message)
        self.state, self.message = state, message
        if changed:
            self.logger("repair_policy", state=state, message=message)

    def select(self, failures, plan):
        if self.cache_error:
            self._status("held", self.cache_error)
            return None
        if self.packets_started >= self.max_packets:
            self._status("exhausted", "The repair packet limit for this run has been reached.")
            return None
        self.held_failures = self.unchanged_failures = 0
        tasks = {task["id"]: task for task in plan.get("tasks", [])}
        families = {identifier: _command_family(task) for identifier, task in tasks.items()}
        family_job_identifiers = {}
        for identifier, task in tasks.items():
            job_identifiers = family_job_identifiers.setdefault(families[identifier][0], set())
            for value in [identifier, *task.get("argv", [])]:
                job_identifiers.update(D77_JOB_IDENTIFIER.findall(str(value)))
        execution_states = plan.get("execution_states", {})
        states = {identifier: value.get("state", "pending") if isinstance(value, dict) else value
                  for identifier, value in execution_states.items()}
        groups, failure_details = {}, {}
        for failure in failures:
            identifier = failure.get("id")
            if identifier not in tasks or failure.get("state", "failed") != "failed":
                continue
            failure_details[identifier] = failure
            states[identifier] = "failed"
            family, command = families[identifier]
            diagnostic = _stable_diagnostic(failure)
            source_validation = PARSER_EXCEPTION.match(diagnostic) or D77_VALIDATION.search(diagnostic)
            if ((not source_validation and WONDER_RECOVERY_HOLD.search(diagnostic))
                    or (HTTP_HOLD if source_validation else NETWORK_HOLD).search(diagnostic)):
                self.held_failures += 1
                continue
            cause_key = _digest([family, diagnostic])
            group = groups.setdefault(cause_key, {"family": family, "command": command,
                                                  "diagnostic": diagnostic, "failures": [],
                                                  "previous_cause_keys": {cause_key}})
            group["failures"].append(identifier)
            if D77_DIAGNOSTIC_JOB in diagnostic:
                legacy_diagnostic = _stable_diagnostic(failure, normalize_job_identifiers=False)
                group["previous_cause_keys"].add(_digest([family, legacy_diagnostic]))
                family_job_identifiers[family].update(D77_JOB_IDENTIFIER.findall(legacy_diagnostic))
        for cause_key, group in list(groups.items()):
            if D77_DIAGNOSTIC_JOB in group["diagnostic"]:
                # Older keys included the per-job D77 identifier. Check known
                # siblings too, so normalization cannot reopen an unrelated
                # failed/partial repair when the next sibling reaches it.
                for job_identifier in family_job_identifiers[group["family"]]:
                    legacy_diagnostic = group["diagnostic"].replace(D77_DIAGNOSTIC_JOB, job_identifier)
                    group["previous_cause_keys"].add(_digest([group["family"], legacy_diagnostic]))
            group["previous_cause_keys"].intersection_update(self.attempts)
            previous_records = [self.attempts[key] for key in group["previous_cause_keys"]]
            if any(previous["run_id"] == self.run_id or
                   (not self.retry_development and not is_legacy_async_serialization_failure(previous))
                   for previous in previous_records):
                self.unchanged_failures += len(group["failures"])
                del groups[cause_key]
        if not groups:
            self._status("held" if self.held_failures else "unchanged" if self.unchanged_failures else "ready",
                         f"No new repair cause: {self.held_failures} access/transport/recovery holds; {self.unchanged_failures} unchanged failures already attempted.")
            return None
        context = {"plan_id": plan.get("id", ""), "plan_path": str(self.path.parent / "plan.json"),
                   "task_overrides_path": "execution/task_overrides.json", "failed_tasks": [], "failure_families": [],
                   "repair_scope": "Read the saved plan for exact commands. Repair failed and pending family tasks with new scripts and explicit revisions. Do not edit entrypoints used by running tasks or change running, succeeded, or interrupted tasks. Omitted sibling IDs remain discoverable from the plan and command family."}
        cause_keys = []
        for cause_key, group in sorted(groups.items()):
            if len(cause_keys) >= 8:
                break
            matching = sorted(identifier for identifier, (family, _) in families.items() if family == group["family"])
            eligible = [identifier for identifier in matching if states.get(identifier, "pending") in {"pending", "failed", "blocked"}]
            family_context = {"cause_key": cause_key, "command": group["command"], "revision": group["family"][1],
                              "diagnostic": group["diagnostic"], "matching_family_task_ids": eligible[:60],
                              "matching_family_count": len(eligible),
                              "running_task_ids": [identifier for identifier in matching if states.get(identifier) == "running"][:10],
                              "succeeded_task_ids": [identifier for identifier in matching if states.get(identifier) == "succeeded"][:10]}
            representative = {"id": min(group["failures"]), "state": "failed", "message": group["diagnostic"],
                              "command": group["command"], "revision": group["family"][1]}
            recorded_failure = failure_details[representative["id"]]
            if recorded_failure.get("log_file"):
                representative["log_file"] = redact(str(recorded_failure["log_file"]))
            if recorded_failure.get("exit_code") is not None:
                representative["exit_code"] = recorded_failure["exit_code"]
            if FCC_TIMEOUT_RECOVERY.match(group["diagnostic"]):
                representative["recovery_kind"] = "fcc_timeout_after_bounded_recovery"
            context["failed_tasks"].append(representative)
            context["failure_families"].append(family_context)
            if len(json.dumps(context, ensure_ascii=False).encode()) > MAX_CONTEXT_BYTES:
                context["failed_tasks"].pop()
                context["failure_families"].pop()
                break
            cause_keys.append(cause_key)
        if not cause_keys:
            self._status("held", "Repair context exceeds the bounded input limit.")
            return None
        identifier = "repair-" + _digest(cause_keys)[:20]
        attempts = dict(self.attempts)
        for cause_key in cause_keys:
            previous = attempts.get(cause_key)
            record = {"identifier": identifier, "run_id": self.run_id, "state": "selected",
                      "request_protocol": REQUEST_PROTOCOL_VERSION}
            if previous:
                superseded = {key: value for key, value in previous.items() if key != "superseded_attempts"}
                record["superseded_attempts"] = [*previous.get("superseded_attempts", []), superseded][-MAX_SUPERSEDED_ATTEMPTS:]
            # Preserve legacy per-job entries verbatim. The canonical entry's
            # protocol marker prevents another automatic upgrade retry.
            legacy_keys = sorted(groups[cause_key]["previous_cause_keys"] - {cause_key})
            if legacy_keys:
                record["superseded_cause_keys"] = legacy_keys[:8]
                record["superseded_cause_count"] = len(legacy_keys)
            attempts[cause_key] = record
        if not self._save(attempts):
            return None
        self.packets_started += 1
        self._status("repairing", f"Selected repair packet {self.packets_started}/{self.max_packets} for {len(cause_keys)} shared causes.")
        return {"identifier": identifier, "context": context, "cause_keys": cause_keys,
                "handled_failure_ids": sorted({failure_id for cause_key in cause_keys for failure_id in groups[cause_key]["failures"]})}

    def finish(self, packet, state, message=""):
        attempts = dict(self.attempts)
        for cause_key in packet.get("cause_keys", []):
            previous = attempts.get(cause_key, {})
            if previous.get("run_id") == self.run_id and previous.get("identifier") == packet.get("identifier"):
                attempts[cause_key] = {**previous, "state": str(state), "message": redact(message)[:600]}
        if self._save(attempts):
            self._status(str(state), redact(message)[:600] or "The bounded repair packet finished.")

    def summary(self):
        return {"state": self.state, "packets_started": self.packets_started, "max_packets": self.max_packets,
                "held_failures": self.held_failures, "unchanged_failures": self.unchanged_failures,
                "message": self.message}
