"""Budgeted, resumable repairs for native evidence, measurements and synthesis.

Corrections are developed while independent workers continue, checked with a
focused reproduction, retained with checked hashes, and bound to later task invocations. Running
workers retain their immutable reader binding. Retained data, owner rulings,
runtime controls and the spending ledger are not editable.
"""
from __future__ import annotations

import ast
import builtins
from contextlib import contextmanager, nullcontext
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import signal
import sqlite3
import subprocess
import sys
import threading
import time
import types

from substancenet_census_worker import CensusDevelopmentWorker as DevelopmentWorker, dependency_paths
from substancenet_execution_repairs import RepairPolicy, _command_family, _digest, _stable_diagnostic
from substancenet_execution_state import atomic_json, read_spending, redact, utc_now

REPAIR_VERSION = 2
CENSUS_EVIDENCE_VERSION = "census-metadata-1"
CANDIDATE_NAME = "substancenet_census_inventory.py"
CHECK_NAME = "check_census_reader.py"
REPAIR_MODULES = (CANDIDATE_NAME, "substancenet_census_readers.py", "substancenet_census_storage.py",
                  "substancenet_census_analysis.py", "substancenet_census_measurements.py",
                  "substancenet_census_worker_metadata.py", "substancenet_census_worker_acs_archives.py",
                  "substancenet_census_worker_measurement.py", "substancenet_census_worker_catalog.py",
                  "substancenet_census_worker_collection.py",
                  "substancenet_census_policy.py", "substancenet_census_publication.py", "substancenet_census_sync.py")
POLICY_NAME = "substancenet_census_policy.py"
MAX_SOURCE_BYTES = 500_000
WORKER_MODULE_NAME = re.compile(r"substancenet_census_worker_[a-z][a-z0-9_]{0,70}\.py")
REQUIRED_FUNCTIONS = {
    "discover_sources": ("repository", "snapshot"),
    "inventory_source": ("repository", "snapshot", "source", "production_root", "workspace", "emit", "cancelled"),
    "profile_source": ("repository", "snapshot", "record", "workspace", "options", "emit", "cancelled"),
}
ANALYSIS_FUNCTIONS = {
    "write_incremental_overview": ("repository", "snapshot", "source_records", "output_directory", "run_context", "emit", "cancelled"),
    "write_metadata_checkpoint": ("repository", "snapshot", "source_records", "output_directory", "run_context", "emit", "cancelled"),
    "synthesize": ("repository", "snapshot", "source_records", "output_directory", "run_context", "emit", "cancelled"),
}
for _phase_name in ("prepare_analysis", "prepare_catalog_jobs", "finalize_metadata_checkpoint", "finalize_analysis"):
    ANALYSIS_FUNCTIONS[_phase_name] = ANALYSIS_FUNCTIONS["synthesize"]
REPAIR_INSTRUCTIONS = """CURRENT AUTHORIZED TASK: complete the metadata-first SubstanceNet census efficiently.
The census accounts for every acquired source/product/artifact and establishes
sizes, native fields/types/meaning/units/identifiers/grain, temporal coverage,
relationships, source contributions, master-storage estimates and future
snapshot/preservation proposals. It does not construct the master or perform
exhaustive record validation. Reuse retained dictionaries, manifests, recorded
counts, already validated schemas and completed receipts. Inspect payloads only
to resolve an identified missing census fact. Associate a shared schema once
with its exact release/partition group. Do not rescan all JSON records to
rediscover a known schema or put per-record counters in disk-backed mappings.
Use compact bounded working state and coarse batches; preserve ordinary schema,
provenance, suppression and missing-value distinctions. Proposed sizes must say
whether recorded, measured or estimated. Samples cannot claim exhaustive fields.

Methods and routine implementation fixes are delegated. Diagnose source errors
and sustained throughput problems while independent work continues. Change the
needed worker code, cache behavior, batching or partitioning. Progress in bytes
alone does not prove the current method is efficient. No CPU-core worker cap,
whole-census read cutoff or lifetime model-call limit may be added. Existing
explicit monetary and owner-configured allowances remain enforced.
For a resource or measurement constraint, first adapt the working method
within those limits. A temporarily occupied lease is a scheduler wait. Never
raise an explicit allowance or delete retained evidence as a repair.

The editable_files list names the allowed isolated code modules. New
substancenet_census_worker_<descriptive_name>.py helpers are permitted. Preserve
public synchronous signatures and the census-metadata-1 completion contract.
substancenet_census_policy.py is the editable scheduling method. Its decide(context)
function can change job order, concurrency requests, initial working-memory
requests and diagnosis cadence using ready/running work, measured operation
costs, current capacity and owner instructions. It must return the documented
decision fields, account for every job and preserve owner limits. The runtime
separately validates decisions and enforces spending, pause/stop, workers and
host memory; those guards are not editable. A changed owner instruction is an
actionable planning request even when no worker has raised an exception.
The old native-evidence-2 completion policy and exhaustive v9 bundles are
historical implementation evidence, not instructions to restore that policy.
Valid completed v9 evidence can be reused after current input validation; never
force success, hide missing metadata, erase issues, or skip acquired products.
A genuinely undocumented fact stays explicitly unresolved after available
metadata and targeted evidence were checked. A broken reader or failed probe is
technical work for the agent, not an owner question or data exclusion.

Change only isolated code and check_census_reader.py. The real repository,
production data, runtime, controls, credentials, receipts and spending ledger
remain read-only. Do not acquire new data, rewrite originals, construct a master,
perform cleanup, select scientific transforms, or change owner rulings. Use
install_dependency for private Python reader dependencies when actually needed.
Run one focused reproduction proving the cause is fixed, data/fields retained,
completion truthful and repeated work avoided. No broad production validation.
Return completion JSON with empty plan_path and explicit repaired_source_rows
covered by the check. Row 0 means analysis. Return partial with verified rows
as soon as independent fixes are ready; retain unresolved causes precisely.
A passing focused check means ready for the real retry, not production complete.

For missing credentials, exhausted authorized funds, genuinely unavailable new
input, inaccessible evidence, or a scientific choice, return blocked and name
the exact external dependency and required owner action. Otherwise continue
technical diagnosis using retained work and a different evidenced strategy.
Do not ask the owner to interpret a retry count or authorize ordinary repairs.

Conserve elapsed time and model tokens: repair shared causes together, reuse
working helpers and cache valid asset results. For a slow operation, use the
elapsed/CPU/progress evidence to identify unnecessary data scans or metadata
expansion. For memory pressure, release durable batches and use coarse catalog
storage; do not replace cheap dictionary operations with SQLite calls in inner
record loops. Source receipts may be lazy catalog references. Read them through
substancenet_census_storage.read_source_receipt; inspect only relevant slices.
The checked bundle is immutable and applies only to later worker invocations.
Publication and repository-synchronization code are also repairable in the
checked bundle. Preserve authentication handling, owner controls, authorized
document hashes, unrelated local edits and all spending records. Prove the
technical publication correction in an isolated repository; never force-push,
erase owner changes or use a credential question to conceal a software failure.
"""


def _sha256(body):
    return hashlib.sha256(body).hexdigest()


def _bundle_digest(bundle):
    return _sha256(json.dumps({name: _sha256(body) for name, body in sorted(bundle.items())}, sort_keys=True).encode())


def _git(repository, *arguments, binary=False):
    result = subprocess.run(["git", "-C", str(repository), *arguments], capture_output=True, text=not binary, timeout=30)
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace") if binary else result.stderr
        raise RuntimeError("Repair Git operation failed: " + redact(detail)[-1600:])
    return result.stdout if binary else result.stdout.strip()


def _read_code(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("Repair source must be an ordinary file at most 500,000 bytes: " + str(path))
    return path.read_bytes()


def _source_contract(body, filename=CANDIDATE_NAME):
    tree = ast.parse(body)
    required = REQUIRED_FUNCTIONS if filename == CANDIDATE_NAME else ANALYSIS_FUNCTIONS if filename == "substancenet_census_analysis.py" else {"decide": ("context",)} if filename == POLICY_NAME else {}
    functions = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for name, parameters in required.items():
        node = functions.get(name)
        actual = tuple(argument.arg for argument in [*node.args.posonlyargs, *node.args.args]) if node is not None else ()
        if node is None or isinstance(node, ast.AsyncFunctionDef) or actual != parameters or node.args.vararg or node.args.kwarg or node.args.kwonlyargs:
            raise ValueError("Repair changed the synchronous public signature of " + filename + ":" + name)
    versions = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(target, ast.Name) and target.id == "VERSION" for target in node.targets)]
    if filename == CANDIDATE_NAME and (len(versions) != 1 or not isinstance(versions[0], str)):
        raise ValueError("The inventory module must declare one literal VERSION.")
    if filename == CANDIDATE_NAME:
        evidence_versions = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "EVIDENCE_VERSION" for target in node.targets)]
        if evidence_versions != [CENSUS_EVIDENCE_VERSION]:
            raise ValueError("Repair must preserve the metadata census completion contract.")
    if filename == POLICY_NAME:
        policy = _policy_function(body)
        for ready in ([], [{"work_id": "one"}, {"work_id": "two", "estimated_seconds": 3}]):
            context = {"settings": {"max_workers": 8, "workers": "auto", "worker_stall_seconds": 300},
                       "ready": ready, "running": [], "capacity": {}, "owner_instructions": ""}
            _validated_policy_decision(policy(context), context)
    if filename == "substancenet_census_publication.py":
        classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
        declaration = classes.get("CensusPublication")
        constructor = next((node for node in declaration.body if isinstance(node, ast.FunctionDef) and node.name == "__init__"), None) if declaration else None
        expected = ("self", "repository", "state_directory", "logger", "snapshot", "enabled", "publish_every", "deadline", "stop_event")
        if (constructor is None or tuple(arg.arg for arg in constructor.args.args) != expected
                or constructor.args.vararg or constructor.args.kwarg or constructor.args.kwonlyargs):
            raise ValueError("CensusPublication must preserve its explicit public constructor")
    return versions[0] if versions else None


def _policy_function(body):
    """Load a pure scheduling calculation without file, process or ledger APIs."""
    tree = ast.parse(body)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.While, ast.With, ast.AsyncWith, ast.ClassDef, ast.Global, ast.Nonlocal)):
            raise ValueError("Scheduling policy must be a pure bounded calculation without imports or external state")
        if isinstance(node, ast.Name) and node.id.startswith("__") or isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ValueError("Scheduling policy cannot inspect runtime internals")
    names = ("abs", "all", "any", "bool", "dict", "enumerate", "float", "int", "isinstance", "len", "list",
             "max", "min", "range", "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip")
    scope = {"__builtins__": {name: getattr(builtins, name) for name in names}}
    exec(compile(tree, POLICY_NAME, "exec"), scope)
    if not callable(scope.get("decide")):
        raise ValueError("Scheduling policy must define decide(context)")
    return scope["decide"]


def _validated_policy_decision(value, context):
    allowed = {"max_parallel_tasks", "preferred_order", "initial_memory_bytes", "diagnostic_seconds"}
    if not isinstance(value, dict) or set(value) - allowed:
        raise ValueError("Scheduling policy returned unsupported fields")
    settings = context.get("settings", {})
    owner_maximum = max(1, int(settings.get("max_workers", 8)))
    workers = settings.get("workers", "auto")
    if workers != "auto":
        owner_maximum = min(owner_maximum, max(1, int(workers)))
    concurrency = value.get("max_parallel_tasks", owner_maximum)
    if type(concurrency) is not int or concurrency < 1:
        raise ValueError("Scheduling policy must admit positive concurrency; owner pause/stop is enforced separately")
    ready = context.get("ready", context.get("ready_jobs", []))
    ready = list(ready.values()) if isinstance(ready, dict) else ready
    identities = [item["work_id"] for item in ready]
    order = value.get("preferred_order", [])
    if not isinstance(order, list) or len(set(order)) != len(order) or set(order) - set(identities):
        raise ValueError("Scheduling policy named duplicate or unknown work")
    grants = value.get("initial_memory_bytes", {})
    if (not isinstance(grants, dict) or set(grants) - set(identities)
            or any(type(amount) is not int or amount <= 0 for amount in grants.values())):
        raise ValueError("Scheduling policy memory hints must be positive byte counts for known work")
    interval = value.get("diagnostic_seconds", settings.get("worker_stall_seconds", 300))
    if type(interval) not in {int, float} or not math.isfinite(interval) or interval < 0:
        raise ValueError("Scheduling policy diagnosis interval must be a finite nonnegative duration")
    if not interval and settings.get("worker_stall_seconds", 300):
        raise ValueError("Scheduling policy cannot silently disable live diagnosis")
    return {"max_parallel_tasks": min(concurrency, owner_maximum),
            "preferred_order": order + [identity for identity in identities if identity not in order],
            "initial_memory_bytes": dict(grants),
            "diagnostic_seconds": 0 if settings.get("worker_stall_seconds", 300) == 0 else interval}


def _authorized_module(filename, required):
    return filename in required or bool(WORKER_MODULE_NAME.fullmatch(filename))


def _valid_repaired_rows(value):
    return (isinstance(value, list) and bool(value) and all(type(row) is int and row >= 0 for row in value)
            and len(value) == len(set(value)))


def _bounded_memory_observation(value, depth=0):
    """Carry allocation/capacity evidence, without embedding records or catalogs."""
    if not isinstance(value, dict) or depth >= 4:
        return {}
    allowed = {"pid", "resident_bytes", "peak_resident_bytes", "memory_allowance_bytes", "allowance_bytes",
               "last_allowance_bytes", "next_allowance_bytes", "maximum_working_allowance_bytes",
               "required_bytes", "maximum_bytes", "available_bytes", "memory_available_bytes",
               "memory_total_bytes", "headroom_bytes", "repair_reserve_bytes", "reserved_bytes", "unreserved_bytes",
               "active_reservations", "workers_resident_bytes", "parent_resident_bytes", "process_resident_bytes",
               "cpu_seconds", "process_cpu_seconds", "parent_cpu_seconds", "workers_cpu_seconds",
               "process_cpu_equivalents", "effective_cpu_count", "memory_yields", "exit_code", "signal",
               "cancel_reason", "mode", "policy", "scope", "history", "memory", "worker_process"}
    result = {}
    for key in sorted(set(value) & allowed):
        item = value[key]
        if isinstance(item, dict):
            result[key] = _bounded_memory_observation(item, depth + 1)
        elif isinstance(item, str):
            result[key] = redact(item)[:1000]
        elif item is None or isinstance(item, (int, float, bool)):
            result[key] = item
    return result


def _capture_partial_candidate(workspace, required):
    """Capture only the authorized implementation/check before ordinary rollback."""
    names = set(filter(None, _git(workspace, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")))
    allowed = {name for name in names if _authorized_module(name, required)}
    if (not set(required).issubset(allowed) or CHECK_NAME not in names
            or names - {*allowed, CHECK_NAME, ".gitignore"} or _git(workspace, "diff", "--", ".gitignore")):
        raise ValueError("Partial candidate does not preserve the authorized code/check scope.")
    if any(path.is_symlink() for path in workspace.rglob("*") if ".git" not in path.relative_to(workspace).parts):
        raise ValueError("Partial candidate contains a symbolic link.")
    return {name: _read_code(workspace / name) for name in [*sorted(allowed), CHECK_NAME]}


def _enable_verified_partial_results(worker, required):
    """Adapt this census worker without changing the shared worker's permissions.

    The shared DevelopmentWorker deliberately restores all non-complete edits
    and drops extra completion fields. These instance-local hooks preserve an
    explicitly claimed subset before that rollback. Rollback still runs. Only
    a result carrying its original passing-test flag can restore the isolated
    candidate for this supervisor's independent verification and scoped binding.
    """
    if getattr(worker, "_census_partial_results_enabled", False):
        return worker
    state = {}
    original_develop = worker.develop
    original_request = getattr(worker, "_request", None)
    original_recover = getattr(worker, "_recover_incomplete_edits", None)

    if original_request is not None:
        def request(*args, **kwargs):
            response = original_request(*args, **kwargs)
            try:
                result = json.loads(getattr(response, "output_text", "") or "{}")
                if isinstance(result, dict) and "repaired_source_rows" in result:
                    state["rows"] = result["repaired_source_rows"]
            except (ValueError, TypeError):
                pass
            return response
        worker._request = request

    if original_recover is not None:
        def recover(previous, attempt_directory):
            if _valid_repaired_rows(state.get("rows")):
                try:
                    state["candidate"] = _capture_partial_candidate(Path(worker.repository), required)
                except (OSError, ValueError, RuntimeError) as error:
                    state["capture_error"] = redact(str(error))
            return original_recover(previous, attempt_directory)
        worker._recover_incomplete_edits = recover

    def develop(*args, **kwargs):
        state.clear()
        result = dict(original_develop(*args, **kwargs))
        rows = state.get("rows", result.get("repaired_source_rows"))
        if rows is not None:
            result["repaired_source_rows"] = rows
        if result.get("state") == "partial" and result.get("tests_passed") and _valid_repaired_rows(rows):
            candidate = state.get("candidate")
            if candidate:
                for name, body in candidate.items():
                    path = Path(worker.repository) / name
                    if path.is_symlink() or not path.resolve().is_relative_to(Path(worker.repository).resolve()):
                        raise ValueError("Partial candidate restoration would escape the isolated checkout.")
                    path.write_bytes(body)
                result["partial_candidate_restored"] = True
                result["partial_candidate_sha256"] = {name: _sha256(body) for name, body in candidate.items()}
            elif original_recover is not None:
                result["partial_candidate_recovery_error"] = state.get("capture_error", "No authorized checked partial candidate was retained.")
        return result
    worker.develop = develop
    worker._census_partial_results_enabled = True
    return worker


MEMORY_GUARD_CODE = """import os, resource, sys
limit = int(sys.argv[1])
maximum = max(limit, int(sys.argv[2]))
try:
    with open('/proc/self/statm', 'r', encoding='ascii') as stream:
        pages = [int(value) for value in stream.read().split()[:2]]
    page_size = os.sysconf('SC_PAGE_SIZE')
    overhead = max(0, (pages[0] - pages[1]) * page_size)
    limit += overhead
    maximum += overhead
except (OSError, ValueError, IndexError):
    pass
if sys.argv[3]:
    with open(sys.argv[3], 'w', encoding='ascii') as stream:
        stream.write(str(os.getpid()))
old_soft, old_hard = resource.getrlimit(resource.RLIMIT_AS)
if old_hard != resource.RLIM_INFINITY:
    maximum = min(maximum, old_hard)
resource.setrlimit(resource.RLIMIT_AS, (min(limit, maximum), maximum))
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name] = '1'
os.execv(sys.argv[4], sys.argv[4:])
"""


def _repair_memory_guard(callback, release=None):
    if callback is None:
        return None
    try:
        allowance = callback()
    except Exception as error:
        raise RuntimeError("Repair memory admission did not permit a subprocess: " + redact(str(error))) from error
    if (not isinstance(allowance, dict) or type(allowance.get("address_space_bytes")) is not int
            or allowance["address_space_bytes"] <= 0):
        if release is not None:
            release(allowance)
        raise RuntimeError("Repair memory admission did not provide a positive address-space allowance; no subprocess was launched.")
    return allowance


@contextmanager
def _repair_memory_lease(callback, release=None):
    allowance = _repair_memory_guard(callback, release)
    try:
        yield allowance
    finally:
        if allowance is not None and release is not None:
            release(allowance)


def _guarded_argv(command, allowance, pid_path=None):
    if allowance is None:
        return command
    if pid_path is None:
        pid_path = allowance.get("pid_path", "")
    return [sys.executable, "-B", "-c", MEMORY_GUARD_CODE, str(allowance["address_space_bytes"]),
            str(allowance.get("maximum_address_space_bytes", allowance["address_space_bytes"])),
            str(pid_path or ""), *command]


def _enable_repair_memory_guard(worker, callback, release=None):
    if callback is None or getattr(worker, "_census_memory_guard_enabled", False):
        return worker
    original = getattr(worker, "_run_shell", None)
    if original is None:
        return worker
    def guarded_shell(command, description, attempt_directory):
        with _repair_memory_lease(callback, release) as allowance:
            argv = _guarded_argv(["/bin/bash", "-c", command], allowance)
            result = original(shlex.join(argv), description, attempt_directory)
            allowance["completed"] = result.get("exit_code") == 0
            if re.search(r"MemoryError|Cannot allocate memory|failed to map segment from shared object", str(result.get("output", ""))):
                allowance["memory_failure"] = True
            result["memory_guard"] = allowance
            return result
    worker._run_shell = guarded_shell
    worker._census_memory_probe = (callback, release)
    worker._census_memory_guard_enabled = True
    return worker


class CensusRepairPolicy(RepairPolicy):
    """Persist attempts while reopening work after a changed recovery condition."""
    def __init__(self, state_directory, run_id, logger, max_packets):
        if max_packets is not None and (type(max_packets) is not int or max_packets < 0):
            raise ValueError("Census repair packets must be a nonnegative integer or unlimited.")
        super().__init__(state_directory, run_id, logger, retry_development=False, max_packets=0)
        self.max_packets = math.inf if max_packets is None else max_packets
        self._continuing_records = {}
        self.control_revision = "census-agent-12"
        self.audit_path = Path(state_directory) / "census/repair-attempt-history.jsonl"

    def _save(self, attempts):
        merged = dict(attempts)
        for cause, previous in self._continuing_records.items():
            if cause not in merged:
                merged[cause] = previous
            else:
                current = dict(merged[cause])
                history = [*previous.get("superseded_attempts", []),
                           {key: value for key, value in previous.items() if key != "superseded_attempts"}]
                current["superseded_attempts"] = history[-4:]
                merged[cause] = current
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        changes = {key: {"before": self.attempts.get(key), "after": value} for key, value in merged.items()
                   if self.attempts.get(key) != value}
        if changes:
            with self.audit_path.open("a", encoding="utf-8") as stream:
                os.chmod(self.audit_path, 0o600)
                stream.write(redact(json.dumps({"time": utc_now(), "run_id": self.run_id, "changes": changes})) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
        return super()._save(merged)

    def _continuable(self, record):
        if "-census-" not in str(record.get("run_id", "")):
            return False
        state = record.get("state")
        if state in {"resolved", "activated", "completed_without_retry"}:
            return False
        if state in {"pending_after_partial", "continuation_pending", "retry_failed"}:
            return True
        if state in {"retry_wait", "waiting_resources"}:
            return time.time() >= float(record.get("retry_after_epoch") or math.inf)
        if state == "stopped":
            return record.get("run_id") != self.run_id
        if state in {"selected", "repairing", "checking"} and record.get("run_id") != self.run_id:
            return True
        # Version 8 permanently consumed auth/time/call failures. One migration
        # review retains their complete records without silently repeating them.
        if record.get("policy_version") != 3:
            return True
        return record.get("control_revision") != self.control_revision

    def select(self, failures, plan):
        # A verified partial packet consumed its successful causes only. Keep
        # every previous attempt in the journal while making the explicitly
        # unhandled remainder eligible for bounded continuation.
        original = self.attempts
        self._continuing_records = {key: value for key, value in original.items() if self._continuable(value)}
        self.attempts = {key: value for key, value in original.items() if key not in self._continuing_records}
        try:
            packet = super().select(failures, plan)
            continued = bool(packet and set(packet["cause_keys"]) & set(self._continuing_records))
            if packet is None or self.cache_error:
                self.attempts = original
            retained = self._continuing_records
            self._continuing_records = {}
            if packet:
                packet["identifier"] += "-attempt-" + _digest([self.run_id, self.packets_started, self.control_revision])[:10]
                attempts = dict(self.attempts)
                for key in packet["cause_keys"]:
                    previous = retained.get(key, {})
                    attempts[key] = {**attempts[key], "identifier": packet["identifier"], "policy_version": 3,
                                     "control_revision": self.control_revision,
                                     "resume_workspace": previous.get("workspace", previous.get("resume_workspace")),
                                     "resume_receipt": previous.get("receipt_path", previous.get("resume_receipt"))}
                if not self._save(attempts):
                    return None
            elif self.state == "unchanged":
                self._status("needs_attention", "These repair attempts await new instructions, evidence or a changed dependency; their prior work and diagnostics are retained.")
            return packet
        finally:
            self._continuing_records = {}

    def retain_work(self, packet, result):
        attempts = dict(self.attempts)
        for cause in packet["cause_keys"]:
            previous = attempts.get(cause, {})
            if previous.get("identifier") == packet["identifier"]:
                attempts[cause] = {**previous, **{key: result[key] for key in
                    ("workspace", "receipt_path", "continuation_path", "retry_after_epoch", "next_strategy") if key in result}}
        return self._save(attempts)

    def summary(self):
        result = super().summary()
        result["max_packets"] = None if math.isinf(self.max_packets) else self.max_packets
        return result

    def retain_unhandled(self, packet, handled_causes, activation):
        attempts = dict(self.attempts)
        remaining = set(packet["cause_keys"]) - set(handled_causes)
        for cause in remaining:
            previous = attempts.get(cause, {})
            if previous.get("run_id") == self.run_id and previous.get("identifier") == packet["identifier"]:
                attempts[cause] = {**previous, "state": "pending_after_partial", "partial_activation": activation,
                                  "message": "Independent verified targets were activated; this cause remains pending for bounded continuation."}
        return self._save(attempts) if remaining else True


class CensusRepairSupervisor:
    def __init__(self, run):
        self.run = run
        self.repository = Path(run.repository).resolve()
        self.state_directory = Path(run.state_directory).resolve()
        self.run_id, self.snapshot = str(run.run_id), str(run.args.snapshot)
        self.base_path = Path(__file__).with_name(CANDIDATE_NAME)
        self.base_bundle = {name: _read_code(self.base_path.with_name(name)) for name in REPAIR_MODULES}
        for name, body in self.base_bundle.items():
            _source_contract(body, name)
        self.base_sha256 = _bundle_digest(self.base_bundle)
        self.cache_version = _source_contract(self.base_bundle[CANDIDATE_NAME])
        self.budget_usd = float(getattr(run.args, "budget_usd", 10))
        self.project_budget_usd = float(getattr(run.args, "project_budget_usd", 650))
        self.max_model_calls = getattr(run.args, "max_model_calls", None)
        self.max_packets = getattr(run.args, "max_repair_packets", None)
        repair_minutes = getattr(run.args, "repair_minutes", None)
        self.packet_seconds = None if repair_minutes is None else float(repair_minutes) * 60
        self.effort = str(getattr(run.args, "reasoning_effort", "low"))
        if (not math.isfinite(self.budget_usd) or self.budget_usd < 0 or not math.isfinite(self.project_budget_usd)
                or self.project_budget_usd <= 0
                or any(value is not None and (type(value) is not int or value < 0) for value in (self.max_model_calls, self.max_packets))
                or self.packet_seconds is not None and (not math.isfinite(self.packet_seconds) or self.packet_seconds <= 0)
                or self.effort not in {"low", "medium", "high"}):
            raise ValueError("Invalid census repair spending, call, packet, time or effort setting.")
        self.policy = CensusRepairPolicy(self.state_directory, self.run_id, run.logger, self.max_packets)
        self._worker = None
        self.control_revision = "census-agent-12"
        self._credential_epoch = 0
        self._paused = False
        self._worker_settings = {}
        self._recovery_ledger = None
        self._recovery_notice = None
        self._lock = threading.RLock()
        self._development_lock = threading.RLock()
        self._modules, self._active = {}, {}
        self._corrections_by_cause, self._activation_manifests = {}, {}
        self._analysis_active = None
        self._policy_active, self._policy_cache, self._policy_issue = None, {}, None
        self._work_targets_context = []
        self._active_packet, self._packet_stage = None, None
        self._pending_retries, self._external_dependencies = {}, {}
        self._updated_utc = utc_now()
        self._state, self._message = "watching", "Watching source failures and progress diagnostics; ordinary progress uses no model calls."
        self._activation_holds, self._closed, self._ledger_error = [], False, None
        self._retained_prior_activations = []
        self._migration_candidates = []
        try:
            self._prior_calls = self._ledger_calls()
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:
            self._prior_calls, self._ledger_error = 0, "Cannot read the existing spending ledger: " + redact(str(error))
        self._load_activations()
        hold = self._preflight()
        if hold:
            self._state, self._message = hold

    def reconfigure(self, settings, revision, credentials_changed=False):
        """Apply explicit owner controls to the existing supervisor and ledger."""
        previous = (self.budget_usd, self.project_budget_usd, self.max_model_calls, self.max_packets,
                    self.packet_seconds, self.effort, self._paused, self.control_revision)
        budget = float(settings.get("budget_usd", self.budget_usd))
        project = float(settings.get("project_budget_usd", self.project_budget_usd))
        calls = settings.get("max_model_calls", self.max_model_calls)
        packets = settings.get("max_repair_packets", self.max_packets)
        minutes = settings.get("repair_minutes", None if self.packet_seconds is None else self.packet_seconds / 60)
        seconds = None if minutes is None else float(minutes) * 60
        effort = settings.get("reasoning_effort", self.effort)
        if (not math.isfinite(budget) or budget < 0 or not math.isfinite(project) or project <= 0
                or any(value is not None and (type(value) is not int or value < 0) for value in (calls, packets))
                or seconds is not None and (not math.isfinite(seconds) or seconds <= 0)
                or effort not in {"low", "medium", "high"}):
            raise ValueError("Invalid live repair allowance; the previous controls remain active.")
        with self._lock:
            self.budget_usd, self.project_budget_usd = budget, project
            self.max_model_calls, self.max_packets, self.packet_seconds, self.effort = calls, packets, seconds, effort
            self._paused = settings.get("action", settings.get("state", "run")) == "pause"
            self.control_revision = str(revision)
            if credentials_changed:
                self._credential_epoch += 1
            self.policy.max_packets = math.inf if packets is None else packets
            self.policy.control_revision = self.control_revision + ":credential-" + str(self._credential_epoch)
            self._worker_settings.update(settings)
            if self._recovery_ledger is not None:
                with self._recovery_ledger._lock:
                    self._recovery_ledger.run_budget_usd = budget
                    self._recovery_ledger.project_budget_usd = project
            changed = credentials_changed or previous != (budget, project, calls, packets, seconds, effort, self._paused, self.control_revision)
            if self._worker is not None:
                worker_settings = {**settings, "max_model_calls": None if calls is None else max(0, calls-self._prior_calls)}
                self._worker.reconfigure(worker_settings, self.policy.control_revision, credentials_changed)
                if changed:
                    self._worker.deadline = min(getattr(self.run, "deadline", None) or math.inf,
                                                time.monotonic() + seconds if seconds is not None else math.inf)
            if changed:
                self._external_dependencies.clear()
        if changed:
            hold = self._preflight()
            if hold:
                self._status(*hold)
            else:
                self._status("repairing" if self._active_packet else "watching",
                             "Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.")
        return changed

    def _ledger_calls(self):
        path = self.state_directory / "spending.sqlite3"
        if not path.is_file():
            return 0
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as connection:
            return int(connection.execute("SELECT COUNT(*) FROM requests WHERE run_id=?", (self.run_id,)).fetchone()[0])

    def _ensure_recovery_ledger(self, create=False):
        if self._recovery_ledger is not None:
            return self._recovery_ledger
        if self.budget_usd <= 0 or self.max_model_calls == 0 or getattr(self.run.args, "no_development", False):
            return None
        lock = getattr(self.run, "supervisor_lock", None)
        if lock is None or not create and not (self.state_directory / "spending.sqlite3").is_file():
            return None
        from substancenet_census_recovery import CensusRecoveryLedger
        with self._lock:
            if self._recovery_ledger is None:
                self._recovery_ledger = CensusRecoveryLedger(
                    self.state_directory, self.run.identity, self.run_id, self.budget_usd,
                    self.project_budget_usd, supervisor_lock=lock)
        return self._recovery_ledger

    def _totals(self):
        ledger = self._ensure_recovery_ledger()
        if self._worker is not None:
            result = dict(self._worker.totals())
            result["model_calls"] = self._prior_calls + int(result.get("model_calls", 0))
            return result
        if ledger is not None:
            return {**ledger.recovery_summary(), "model_calls": self._prior_calls}
        spending = read_spending(self.state_directory, self.run_id)
        path = self.state_directory / "spending.sqlite3"
        reserved_project = reserved_run = 0.
        if path.is_file():
            with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as connection:
                columns = {row[1] for row in connection.execute("PRAGMA table_info(requests)")}
                if "reservation_usd" in columns:
                    reserved_project, reserved_run = connection.execute(
                        "SELECT COALESCE(SUM(reservation_usd),0), COALESCE(SUM(CASE WHEN run_id=? THEN reservation_usd ELSE 0 END),0) FROM requests WHERE state='pending'",
                        (self.run_id,)).fetchone()
        return {**spending, "model_calls": self._prior_calls,
                "project_reserved_usd": float(reserved_project), "run_reserved_usd": float(reserved_run),
                "blocking_pending_requests": spending.get("pending_requests", 0),
                "remaining_usd": max(0., min(self.budget_usd - spending.get("run_usd", 0) - reserved_run,
                    self.project_budget_usd - spending.get("project_usd", 0) - reserved_project))}

    def _status(self, state, message, **details):
        with self._lock:
            self._state, self._message = state, redact(message)
            self._updated_utc = utc_now()
        self.run.logger("census_repair", state=state, message=message, **details)
        self.run.publish_requested.set()

    def summary(self):
        with self.run.record_lock:
            unresolved_rows = sorted(row for row, source in self.run.sources.items() if source.get("state") == "failed")
        with self._lock:
            detail = {**self.policy.summary(), "state": self._state, "message": self._message,
                      "max_model_calls": self.max_model_calls, "packet_call_limit": "owner configured only; otherwise no count cutoff",
                      "packet_seconds": self.packet_seconds, "budget_usd": self.budget_usd, "project_budget_usd": self.project_budget_usd,
                      "model": "gpt-6.2-sol", "reasoning_effort": self.effort, "active_packet": self._active_packet,
                      "updated_utc": self._updated_utc,
                      "pending_retry_sources": sorted({row for pending in self._pending_retries.values() for row in pending["rows"]
                                                       if row > 0 and row not in pending.get("finished_rows", [])}),
                      "pending_retry_work": sorted({work_id for pending in self._pending_retries.values()
                            for work_id, target in pending.get("work_targets", {}).items() if not target.get("finished")}),
                      "policy_revision": (self._policy_active or {}).get("sha256", self.base_sha256),
                      "policy_issue": self._policy_issue,
                      "external_dependencies": list(self._external_dependencies.values()),
                      "activated_targets": len(self._active) + bool(self._analysis_active), "activation_holds": self._activation_holds[-10:],
                      "retained_prior_activations": list(self._retained_prior_activations),
                      "migration_candidates": list(self._migration_candidates),
                      "editable_modules": list(self.base_bundle), "new_worker_modules": WORKER_MODULE_NAME.pattern,
                      "scope": "metadata-first census, targeted gap inspection, measurements and analysis",
                      "activation_policy": "New invocations use immutable checked code; running invocations retain their binding."}
            detail.update(control_revision=self.control_revision,
                          retry_after_epoch=getattr(self._worker, "retry_after_epoch", None),
                          retry_due=any(record.get("run_id") == self.run_id and
                              (record.get("state") in {"continuation_pending", "pending_after_partial", "retry_failed"}
                               or record.get("state") in {"retry_wait", "waiting_resources"} and time.time() >= float(record.get("retry_after_epoch") or math.inf))
                              for record in self.policy.attempts.values()),
                          live_controls=True, private_work_retained=True,
                          request_seconds=getattr(self._worker, "request_seconds", self._worker_settings.get("repair_request_seconds", 120)),
                          shell_seconds=getattr(self._worker, "shell_seconds", self._worker_settings.get("repair_shell_seconds", 120)))
            detail["unresolved_source_rows"] = unresolved_rows
            if unresolved_rows and not self._active_packet and self._state in {"resolved", "completed_without_retry", "watching"}:
                detail.update(state="review_pending", message="Unresolved source failures remain for rows " +
                              ", ".join(map(str, unresolved_rows)) + "; the previous successful repair did not resolve these targets.")
        try:
            return {**detail, **self._totals()}
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:
            return {**detail, "model_calls": self._prior_calls, "spending_error": redact(str(error))}

    def _preflight(self):
        if self.run.cancelled():
            return "stopped", "Census stop/deadline reached; the repair queue remains unfinished."
        if self._paused:
            return "waiting_owner", "Owner paused new repair work; change the live action to run to continue."
        if getattr(self.run.args, "no_development", False) or not self.budget_usd or self.max_model_calls == 0 or self.max_packets == 0:
            return "disabled", "Model repair is disabled by the configured development allowance."
        if self.policy.cache_error or self._ledger_error:
            return "held", self.policy.cache_error or self._ledger_error
        if self.max_packets is not None and self.policy.packets_started >= self.max_packets:
            return "waiting_limit", "The owner-configured repair packet limit was reached; edit OVERRIDES.md to continue."
        if (self._worker is not None and self._worker._client_reset_requested
                and self._worker.hold_state == "waiting_credentials"):
            self._worker.hold_state = self._worker.hold_message = self._worker._api_blocked = None
        if self._worker is not None and self._worker.hold_state:
            retry = self._worker.retry_after_epoch
            if retry is None or time.time() < retry:
                return self._worker.hold_state, self._worker.hold_message
            self._worker.hold_state = self._worker.hold_message = self._worker._api_blocked = None
            self._worker.retry_after_epoch = None
        try:
            totals = self._totals()
        except (OSError, sqlite3.Error, ValueError, RuntimeError) as error:
            return "held", "Cannot read the existing spending ledger: " + redact(str(error))
        if totals.get("api_blocked"):
            return "held", str(totals["api_blocked"])
        blocking = totals.get("blocking_pending_requests", totals.get("pending_requests", 0))
        if blocking or totals.get("unresolved_requests", 0):
            details = [item for item in totals.get("pending_request_details", []) if item.get("disposition") == "blocking"]
            reason = "; ".join(f"{item.get('request_id')} from {item.get('run_id')} at {item.get('started_utc')}; "
                               f"reservation USD {item.get('reservation_usd')}: {item.get('reason')}" for item in details)
            return "held", ("Model repair is blocked by an uncovered pending request. " + reason if reason else
                            "The shared ledger has an unresolved model request; its reservation and prior-run evidence must be verified before repair can continue.")
        if totals.get("covered_orphan_requests"):
            signature = tuple(item.get("request_id") for item in totals.get("pending_request_details", [])
                              if item.get("disposition") == "covered_orphan")
            if signature != self._recovery_notice:
                self._recovery_notice = signature
                self.run.logger("census_request_reservations_retained", request_ids=list(signature),
                    count=totals["covered_orphan_requests"], reserved_usd=totals.get("covered_orphan_reserved_usd", 0),
                    message="Earlier interrupted requests remain unresolved; their full original reservations remain counted. New admission still obeys the existing spending limits.")
                self.run.publish_requested.set()
        if self.max_model_calls is not None and totals.get("model_calls", 0) >= self.max_model_calls:
            return "waiting_limit", "The owner-configured model-call limit was reached; edit OVERRIDES.md to continue."
        if totals.get("remaining_usd", 0) <= 0:
            return "waiting_budget", "The explicit dollar allowance is exhausted or reserved; edit the run or project budget in OVERRIDES.md to continue."
        if not os.environ.get("OPENAI_API_KEY"):
            return "waiting_credentials", "OPENAI_API_KEY is unavailable; supply it through the private credential file. Independent work continues."
        return None

    def _committed(self, relative, expected=None):
        path = self.repository / relative
        if path.is_symlink() or not path.resolve().is_relative_to(self.repository):
            raise ValueError("Repair activation must remain inside the repository.")
        local = _read_code(path)
        if local != _git(self.repository, "show", "HEAD:" + relative, binary=True) or (expected and _sha256(local) != expected):
            raise ValueError("Repair bytes do not match their committed revision: " + relative)
        return local

    def _activation_bytes(self, reference, expected=None):
        """Read committed code or an immutable private no-publication receipt."""
        path = Path(reference)
        if not path.is_absolute():
            return self._committed(reference, expected)
        private_root = self.state_directory / "census/local-repairs"
        root = private_root.resolve()
        if (private_root.is_symlink() or path.is_symlink() or not path.resolve().is_relative_to(root)
                or any(parent.is_symlink() for parent in path.parents if parent != root and parent.is_relative_to(root))):
            raise ValueError("Private repair activation must remain inside its retained state directory.")
        body = _read_code(path)
        if expected and _sha256(body) != expected:
            raise ValueError("Private repair bytes do not match their verified hash: " + str(path))
        return body

    def _load_bundle(self, bundle, directory, roots=None):
        digest = _bundle_digest(bundle)
        loaded = self._modules.setdefault(digest, {})
        standard_import = builtins.__import__
        stems = {Path(name).stem: name for name in bundle}
        def local_import(name, globals=None, locals=None, fromlist=(), level=0):
            if level == 0 and name in stems:
                return load(stems[name])
            return standard_import(name, globals, locals, fromlist, level)
        def load(filename):
            if filename in loaded:
                return loaded[filename]
            module_name = "_census_repair_" + digest + "_" + Path(filename).stem
            module = types.ModuleType(module_name)
            module.__file__, module.__package__ = str(directory / filename), ""
            module.__dict__["__builtins__"] = {**vars(builtins), "__import__": local_import}
            loaded[filename] = module
            sys.modules[module_name] = module
            try:
                exec(compile(bundle[filename], module.__file__, "exec"), module.__dict__)
            except BaseException:
                loaded.pop(filename, None)
                sys.modules.pop(module_name, None)
                raise
            return module
        for name in roots if roots is not None else bundle:
            load(name)
        self._modules[digest] = loaded
        return loaded

    def _activate(self, relative):
        manifest = json.loads(self._activation_bytes(relative))
        if manifest.get("version") != REPAIR_VERSION or manifest.get("snapshot") != self.snapshot:
            return False
        if manifest.get("evidence_contract") != CENSUS_EVIDENCE_VERSION:
            raise ValueError("Historical exhaustive-profile code cannot replace the current metadata census worker.")
        prior_base = manifest.get("runtime_base_sha256") != self.base_sha256
        parent = Path(relative).parent
        digests = manifest.get("files", {})
        if (not set(self.base_bundle).issubset(digests)
                or any(not _authorized_module(name, self.base_bundle) for name in digests)
                or not manifest.get("focused_check", {}).get("passed")):
            raise ValueError("Repair activation lacks its complete checked module bundle.")
        bundle = {name: self._activation_bytes((parent / name).as_posix(), digest) for name, digest in digests.items()}
        self._activation_bytes((parent / CHECK_NAME).as_posix(), manifest["check_sha256"])
        for name, body in bundle.items():
            _source_contract(body, name)
        if _bundle_digest(bundle) != manifest.get("module_sha256"):
            raise ValueError("Repair bundle identity mismatch.")
        targets = manifest.get("targets", [])
        if not targets or any(not isinstance(target, dict) or type(target.get("row")) is not int
                              or target.get("stage") not in set("ABCDEF")
                              or (target["stage"] in "AB" and target["row"] <= 0)
                              or (target["stage"] in "CDEF" and target["row"] != 0) for target in targets):
            raise ValueError("Repair activation targets are invalid.")
        # Disposable workers import checked code with their private reader
        # dependencies. Importing it here would reject those dependencies or
        # expose the supervisor's SDK imports to a worker's environment.
        activation = {"modules": None, "bundle": bundle, "sha256": _bundle_digest(bundle), "manifest": relative,
                      "parent_revision": manifest.get("parent_module_sha256"), "cause_keys": manifest.get("cause_keys", []),
                      "unfinished_rows": manifest.get("unfinished_source_rows", []), "compatible_prior_base": prior_base}
        with self._lock:
            self._activation_manifests[relative] = activation
            if not prior_base:
                for key in activation["cause_keys"]:
                    self._corrections_by_cause[key] = activation
            else:
                self._retained_prior_activations.append({"manifest": relative, "targets": targets,
                    "previous_base": manifest.get("runtime_base_sha256"), "current_base": self.base_sha256,
                    "state": "retained_checked_bundle", "scope": "Exact previously verified targets only; public native contracts rechecked."})
            for target in targets:
                if target["stage"] in "AB":
                    self._active[(target["row"], target["stage"])] = activation
                else:
                    self._analysis_active = activation
            if manifest.get("policy_changed", False):
                self._policy_active = activation
        return True

    def _activate_binding(self, relative):
        binding = json.loads(self._activation_bytes(relative))
        if binding.get("version") != REPAIR_VERSION or binding.get("snapshot") != self.snapshot:
            return False
        original = binding.get("activation_manifest")
        if not isinstance(original, str) or not original.endswith("/activation.json"):
            raise ValueError("A reused correction must identify its checked activation manifest.")
        with self._lock:
            active = self._activation_manifests.get(original)
        if active is None:
            return False
        targets, causes = binding.get("targets", []), binding.get("cause_keys", [])
        if (not targets or not causes or not set(causes).issubset(active["cause_keys"])
                or any(not isinstance(target, dict) or type(target.get("row")) is not int
                       or target["row"] <= 0 or target.get("stage") not in {"A", "B"} for target in targets)
                or binding.get("module_sha256") != active["sha256"]):
            raise ValueError("A reused correction has invalid source/cause bindings.")
        with self._lock:
            for target in targets:
                self._active[(target["row"], target["stage"])] = active
        return True

    def _load_activations(self):
        pending = []
        roots = [self.repository / "execution/census_repairs", self.state_directory / "census/local-repairs"]
        paths = [path for root in roots for path in [*root.glob("*/activation.json"), *root.glob("*/binding-*.json")]]
        for path in paths:
            relative = path.relative_to(self.repository).as_posix() if path.is_relative_to(self.repository) else str(path.resolve())
            try:
                manifest = json.loads(self._activation_bytes(relative))
                if manifest.get("snapshot") == self.snapshot and manifest.get("version") == REPAIR_VERSION:
                    if manifest.get("evidence_contract") != CENSUS_EVIDENCE_VERSION:
                        if path.name == "activation.json":
                            self._migration_candidates.append({"manifest": relative, "targets": manifest.get("targets", []),
                                "state": "historical_reader_reference", "reason": "Old reader code is retained for diagnosis; valid evidence is migrated separately without reactivating exhaustive profiling.",
                                "retained_code_directory": str(self.repository / Path(relative).parent)})
                        continue
                    pending.append((str(manifest.get("created_utc", "")), path.name != "activation.json", relative))
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                self._activation_holds.append(redact(str(error)))
        for _, binding, relative in sorted(pending):
            try:
                activated = self._activate_binding(relative) if binding else self._activate(relative)
                if not activated:
                    raise ValueError("The retained checked correction could not be bound to its recorded targets.")
            except (OSError, ValueError, RuntimeError, KeyError, TypeError, SyntaxError, ImportError) as error:
                self._activation_holds.append(redact(f"{relative}: {type(error).__name__}: {error}"))
                try:
                    manifest = json.loads(self._activation_bytes(relative))
                    self._migration_candidates.append({"manifest": relative, "targets": manifest.get("targets", []),
                        "reason": redact(str(error)), "state": "repair_rebase_required",
                        "retained_code_directory": str(self.repository / Path(relative).parent)})
                except (OSError, ValueError, RuntimeError):
                    pass

    def reader_for(self, source, stage):
        return self.reader_binding(source, stage)[0]

    def _callable_modules(self, active):
        """Lazy compatibility path; normal execution uses process descriptors."""
        with self._lock:
            if active["modules"] is None:
                active["modules"] = self._load_bundle(active["bundle"], (self.repository / active["manifest"]).parent)
            return active["modules"]

    def reader_binding(self, source, stage):
        """Return a callable and its revision from the same immutable binding."""
        with self._lock:
            active = self._active.get((int(source["row"]), stage))
        if active:
            module = self._callable_modules(active)[CANDIDATE_NAME]
        else:
            import substancenet_census_inventory as module
        return (getattr(module, "inventory_source" if stage == "A" else "profile_source"),
                active["sha256"] if active else self.base_sha256)

    def reader_revision(self, source, stage):
        with self._lock:
            active = self._active.get((int(source["row"]), stage))
            return active["sha256"] if active else self.base_sha256

    def _descriptor(self, active, module, function):
        bundle = active["bundle"] if active else self.base_bundle
        directory = ((self.repository / active["manifest"]).parent if active else self.base_path.parent)
        revision = active["sha256"] if active else self.base_sha256
        return {"directory": str(directory.resolve()), "bundle_sha256": revision, "revision": revision,
                "files": {name: _sha256(body) for name, body in bundle.items()},
                "module": module, "function": function,
                "activation_manifest": active["manifest"] if active else None}

    def source_binding(self, source, stage):
        """Describe immutable code for a fresh worker process; no callable crosses IPC."""
        if stage not in {"A", "B"}:
            raise ValueError("Source worker binding requires census stage A or B.")
        with self._lock:
            active = self._active.get((int(source["row"]), stage))
        return self._descriptor(active, Path(CANDIDATE_NAME).stem,
                                "inventory_source" if stage == "A" else "profile_source")

    def analysis_descriptor(self, name):
        if name not in ANALYSIS_FUNCTIONS:
            raise ValueError("Unknown census analysis operation: " + str(name))
        with self._lock:
            active = self._analysis_active
        return self._descriptor(active, "substancenet_census_analysis", name)

    def task_binding(self, module, function):
        """Bind a three-argument independently schedulable task to checked code."""
        filename = module + ".py"
        with self._lock:
            active = self._analysis_active
        bundle = active["bundle"] if active else self.base_bundle
        if filename not in bundle or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", function):
            raise ValueError("Task entrypoint is outside the immutable census bundle")
        functions = {node.name: node for node in ast.parse(bundle[filename]).body if isinstance(node, ast.FunctionDef)}
        node = functions.get(function)
        parameters = [arg.arg for arg in [*node.args.posonlyargs, *node.args.args]] if node is not None else []
        phase = module == "substancenet_census_analysis" and function in ANALYSIS_FUNCTIONS
        expected = list(ANALYSIS_FUNCTIONS[function]) if phase else None
        valid = parameters == expected if phase else len(parameters) == 3 and parameters[-2:] == ["emit", "cancelled"]
        if (node is None or not valid or node.args.vararg or node.args.kwarg
                or any(default is None for default in node.args.kw_defaults)):
            raise ValueError("Task entrypoint must preserve its three-argument task or seven-argument phase contract")
        return self._descriptor(active, module, function)

    def knows_revision(self, revision):
        with self._lock:
            return revision == self.base_sha256 or any(item["sha256"] == revision for item in self._activation_manifests.values())

    def checked_module(self, module):
        filename = module + ".py"
        with self._lock:
            active = self._analysis_active
            bundle = active["bundle"] if active else self.base_bundle
            if filename not in bundle:
                raise ValueError("Checked module is outside the immutable census bundle")
            directory = (self.repository / active["manifest"]).parent if active else self.base_path.parent
            loaded = self._load_bundle(bundle, directory, roots=[filename])[filename]
            loaded.__census_binding_revision__ = active["sha256"] if active else self.base_sha256
            return loaded

    def load_checked_class(self, module, class_name):
        selected = getattr(self.checked_module(module), class_name)
        if not isinstance(selected, type):
            raise ValueError("Checked class binding does not identify a class")
        return selected

    def scheduling_decision(self, context):
        """Run the checked policy; enforce owner limits outside its editable code."""
        context = copy.deepcopy(context)
        with self._lock:
            active = self._policy_active
        bundle = active["bundle"] if active else self.base_bundle
        revision = active["sha256"] if active else self.base_sha256
        key = _sha256(bundle[POLICY_NAME])
        try:
            if key not in self._policy_cache:
                self._policy_cache[key] = _policy_function(bundle[POLICY_NAME])
            decision = _validated_policy_decision(self._policy_cache[key](copy.deepcopy(context)), context)
            self._policy_issue = None
        except Exception as error:
            message = f"Checked scheduling policy rejected: {type(error).__name__}: {error}"
            if self._policy_issue != message:
                self.run.logger("census_policy_rejected", message=message, reader_revision=revision)
            self._policy_issue = message
            decision = _validated_policy_decision(_policy_function(self.base_bundle[POLICY_NAME])(context), context)
            decision["policy_issue"] = message
            decision["rejected_policy_revision"] = revision
            revision = self.base_sha256
        return {**decision, "policy_revision": revision}

    def analysis_for(self, name):
        with self._lock:
            active = self._analysis_active
        if active:
            module = self._callable_modules(active)["substancenet_census_analysis.py"]
        else:
            import substancenet_census_analysis as module
        return getattr(module, name)

    def _owner_instructions(self):
        live = getattr(self.run, "current_instructions", None)
        if live is not None:
            return str(live) + "\n\n" + REPAIR_INSTRUCTIONS
        from substancenet_run import owner_instructions
        instructions = owner_instructions(self.repository)
        overrides = getattr(self.run.publisher, "overrides", None)
        if overrides is not None:
            additional = str(overrides.instructions).strip()
            if additional and additional not in instructions:
                instructions += "\n\n" + additional
        return instructions + "\n\n" + REPAIR_INSTRUCTIONS

    def _worker_event(self, event, **details):
        self.run.logger(event, **details)
        if event.startswith("development_") or event in {"api_start", "api_finish"}:
            message = "Census repair: " + event.replace("_", " ")
            if details.get("description"):
                message += " — " + redact(str(details["description"]))[:250]
            with self._lock:
                if event in {"api_start", "development_start", "development_shell_start"}:
                    self._state = "repairing"
                if event == "development_waiting":
                    self._state = details.get("state", "needs_attention")
                self._message = message
                self._updated_utc = utc_now()
            self.run.publish_requested.set()

    def _workspace(self, packet, seed):
        prior = {record.get("resume_workspace") for cause in packet["cause_keys"]
                 for record in [self.policy.attempts.get(cause, {})] if record.get("resume_workspace")}
        if len(prior) == 1:
            candidate = Path(next(iter(prior)))
            base = (Path(self.run.workspace) / "repair-workspaces").resolve()
            if (not candidate.is_symlink() and candidate.resolve().is_relative_to(base)
                    and (candidate / ".git").is_dir() and all((candidate / name).is_file() for name in seed)):
                self.run.logger("census_repair_continuation", message="Resuming retained private repair work.", workspace=str(candidate))
                return candidate
        repository = Path(self.run.workspace) / "repair-workspaces" / self.run_id / packet["identifier"] / "code"
        repository.mkdir(parents=True, exist_ok=False)
        for name, body in seed.items():
            (repository / name).write_bytes(body)
        (repository / ".gitignore").write_text("__pycache__/\n*.pyc\n", encoding="utf-8")
        _git(repository, "init", "-q")
        _git(repository, "add", "--", *seed, ".gitignore")
        _git(repository, "-c", "user.name=SubstanceNet census", "-c", "user.email=substancenet@localhost",
             "-c", "commit.gpgsign=false", "commit", "-qm", "Stage census code for focused repair")
        return repository

    def _context(self, entries, packet, stage, revision, workspace):
        failures = []
        for source, failure, _ in entries[:12]:
            row = int(source["row"])
            evidence = list(failure.get("evidence", []))
            if row:
                evidence[:0] = [str(self.repository / "snapshots" / self.snapshot / f"row_{row:02d}/manifest.json"),
                                str(Path(self.run.workspace) / f"row_{row:02d}/profile.json")]
            failures.append({"row": row, "source": str(source.get("name", ""))[:500], "stage": stage,
                             "message": redact(str(failure.get("message", "Failed without a diagnostic.")))[:6000],
                             "traceback": redact(str(failure.get("traceback", "")))[-9000:],
                             "diagnostic_kind": failure.get("kind", "execution"),
                             "reader_revision": failure.get("reader_revision"),
                             "work_ids": failure.get("work_ids", [])[:12],
                             "affected_work_count": len(failure.get("work_ids", [])),
                             "workflow_event_kind": failure.get("workflow_event_kind"),
                             "instructions_revision": failure.get("instructions_revision"),
                             "owner_control_revision": failure.get("owner_control_revision"),
                             "constraint": {key: failure.get(key) for key in
                                ("constraint_kind", "limit", "allowed_response", "retry_after_active_work") if key in failure},
                             "progress_observation": {key: failure.get(key) for key in
                                 ("elapsed_seconds", "cpu_seconds", "expected_remaining_seconds", "current_progress", "source_progress")},
                             "resource_observation": _bounded_memory_observation(failure.get("resource_observation", {})),
                             "memory_observation": {**{key: failure[key] for key in
                                ("worker_rss_bytes", "memory_allowance_bytes", "memory_pressure", "oom_context", "exit_code", "signal")
                                if key in failure}, "memory": _bounded_memory_observation(failure.get("memory", {})),
                                "worker_process": _bounded_memory_observation(failure.get("worker_process", {}))},
                             "evidence_paths": [redact(str(value))[:1000] for value in evidence[:10]]})
        while len(json.dumps(failures).encode()) > 45_000 and len(failures) > 1:
            failures.pop()
        return {"phase": "census technical repair", "stage": stage, "snapshot": self.snapshot,
                "real_repository_read_only": str(self.repository), "isolated_editable_repository": str(workspace),
                "editable_files": sorted(path.name for path in workspace.iterdir()
                                         if _authorized_module(path.name, self.base_bundle)) + [CHECK_NAME],
                "new_worker_module_pattern": WORKER_MODULE_NAME.pattern, "seed_bundle_sha256": revision,
                "selected_cause_keys": packet["cause_keys"], "failures": failures, "failed_source_count": len(entries),
                "retained_correction_migrations": [item for item in self._migration_candidates
                    if any(target.get("row") in {int(source["row"]) for source, _, _ in entries} and target.get("stage") == stage
                           for target in item.get("targets", []))],
                "current_runtime_module_paths": [str(self.base_path.with_name(name)) for name in self.base_bundle],
                "python": sys.executable, "configuration": self.run.configuration,
                "focused_check_command": [sys.executable, "-B", CHECK_NAME], "requirements": REPAIR_INSTRUCTIONS}

    def _make_worker(self, workspace):
        deadline = time.monotonic() + self.packet_seconds if self.packet_seconds is not None else math.inf
        if getattr(self.run, "deadline", None):
            deadline = min(deadline, self.run.deadline)
        if self._worker is None:
            self._worker = DevelopmentWorker(workspace, self.state_directory, self.run_id, self.run.identity,
                self._worker_event, deadline, self.run.stop_event, budget_usd=self.budget_usd,
                project_budget_usd=self.project_budget_usd,
                max_calls=None if self.max_model_calls is None else max(0, self.max_model_calls - self._prior_calls),
                model="gpt-6.2-sol", effort=self.effort, instructions_callback=self._owner_instructions)
            recovery_ledger = self._ensure_recovery_ledger(create=True)
            if recovery_ledger is not None:
                self._worker._ledger = recovery_ledger
            _enable_repair_memory_guard(self._worker, getattr(self.run, "memory_repair_allowance", None),
                                       getattr(self.run, "release_memory_repair", None))
        else:
            self._worker.repository, self._worker.deadline = Path(workspace).resolve(), deadline
        self._worker.reconfigure({**self._worker_settings,
                                  "max_model_calls": None if self.max_model_calls is None else max(0, self.max_model_calls-self._prior_calls)},
                                 self.policy.control_revision)
        return self._worker

    def _validate_candidate(self, workspace, seed, result):
        if (result.get("state") not in {"complete", "partial"} or not result.get("tests_passed") or result.get("plan_path")
                or (result.get("state") == "partial" and not _valid_repaired_rows(result.get("repaired_source_rows")))
                or result.get("partial_candidate_recovery_error")):
            raise ValueError("Repair requires changed executable code, a passing focused check and no acquisition plan.")
        names = set(filter(None, _git(workspace, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")))
        modules = {name for name in names if _authorized_module(name, self.base_bundle)}
        if not set(seed).issubset(modules):
            raise ValueError("Repair removed a module from its checked seed bundle.")
        candidate = {name: _read_code(workspace / name) for name in sorted(modules)}
        check = _read_code(workspace / CHECK_NAME)
        if candidate == seed:
            raise ValueError("Repair reported completion without changing its census modules.")
        for name, body in candidate.items():
            _source_contract(body, name)
        ast.parse(check)
        if names - {*candidate, CHECK_NAME, ".gitignore"} or _git(workspace, "diff", "--", ".gitignore"):
            raise ValueError("Repair changed files outside the authorized code modules and focused check.")
        if any(path.is_symlink() for path in workspace.rglob("*") if ".git" not in path.relative_to(workspace).parts):
            raise ValueError("Repair checkout contains a symbolic link.")
        return candidate, check

    def _focused_check(self, workspace, deadline):
        output_path = workspace.parent / "focused-check.log"
        started = time.monotonic()
        check_seconds = float(self._worker_settings.get("repair_shell_seconds", 120))
        limit = min(deadline, started + check_seconds)
        if self.run.cancelled() or limit <= started:
            raise InterruptedError("Census stopped before verifying the repair.")
        environment = {"PATH": os.defpath, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
                       "PYTHONDONTWRITEBYTECODE": "1", "SUBSTANCENET_DEVELOPMENT_ONLY": "1"}
        dependencies = dependency_paths(self.state_directory)
        if dependencies:
            environment["PYTHONPATH"] = os.pathsep.join(dependencies)
        with _repair_memory_lease(getattr(self.run, "memory_repair_allowance", None),
                                  getattr(self.run, "release_memory_repair", None)) as memory_allowance:
            command = _guarded_argv([sys.executable, "-B", CHECK_NAME], memory_allowance)
            with output_path.open("w+b") as stream:
                os.chmod(output_path, 0o600)
                process = subprocess.Popen(command, cwd=workspace, env=environment,
                                           stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
                interrupted = False
                try:
                    while process.poll() is None:
                        if self.run.cancelled() or time.monotonic() >= limit:
                            interrupted = True
                            break
                        try:
                            process.wait(timeout=.25)
                        except subprocess.TimeoutExpired:
                            pass
                finally:
                    if process.poll() is None:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    process.wait()
                stream.seek(0, os.SEEK_END)
                stream.seek(max(0, stream.tell() - 6000))
                output = redact(stream.read(6000).decode("utf-8", "replace"))
                if memory_allowance is not None:
                    memory_allowance["completed"] = not interrupted and process.returncode == 0
                    if re.search(r"MemoryError|Cannot allocate memory|failed to map segment from shared object", output):
                        memory_allowance["memory_failure"] = True
        output_path.write_text(output, encoding="utf-8")
        if interrupted:
            raise InterruptedError(f"The focused repair check reached its stop request or configured {check_seconds:g}-second deadline; candidate is retained.")
        if process.returncode:
            raise ValueError(f"Focused repair check failed with exit {process.returncode}: {output}")
        return {"passed": True, "exit_code": 0, "seconds": round(time.monotonic() - started, 3),
                "command": [sys.executable, "-B", CHECK_NAME], "memory_guard": memory_allowance, "output": output}

    def _promote(self, packet, entries, stage, revision, candidate, check, verification, result):
        identifier = packet["identifier"] + "-" + _bundle_digest(candidate)[:12]
        private = bool(getattr(self.run.args, "no_publish", False))
        root = self.state_directory / "census/local-repairs" if private else self.repository / "execution/census_repairs"
        directory = root / identifier
        relative = str(directory.resolve()) if private else directory.relative_to(self.repository).as_posix()
        if root.is_symlink() or not directory.resolve().is_relative_to(root.resolve()):
            raise ValueError("Repair activation directory escapes its retained root.")
        parent_bundle = next((item["bundle"] for item in self._activation_manifests.values() if item["sha256"] == revision), self.base_bundle)
        manifest = {"version": REPAIR_VERSION, "snapshot": self.snapshot, "run_id": self.run_id, "created_utc": utc_now(),
                    "packet_id": packet["identifier"], "state": "tested_for_retry", "runtime_base_sha256": self.base_sha256,
                    "evidence_contract": CENSUS_EVIDENCE_VERSION,
                    "parent_module_sha256": revision, "module_sha256": _bundle_digest(candidate),
                    "seed_module_sha256": result.get("seed_module_sha256", revision),
                    "files": {name: _sha256(body) for name, body in candidate.items()}, "check_sha256": _sha256(check),
                    "targets": [{"row": int(source["row"]), "stage": stage} for source, _, _ in entries],
                    "repaired_source_rows": [int(source["row"]) for source, _, _ in entries],
                    "unfinished_source_rows": result.get("unfinished_source_rows", []),
                    "work_targets": [{key: event[key] for key in ("work_id", "input_signature", "stage") if key in event}
                                     for event in self._work_targets_context],
                    "policy_changed": candidate[POLICY_NAME] != parent_bundle.get(POLICY_NAME),
                    "result_state": result.get("state", "complete"),
                    "cause_keys": packet["cause_keys"], "focused_check": verification,
                    "summary": redact(str(result.get("summary", "")))[:3000],
                    "model": "gpt-6.2-sol", "reasoning_effort": self.effort,
                    "publication_state": "private_only" if private else "repository_checkpoint",
                    "activation_policy": "immutable code bound only to later task invocations",
                    "scope": "Technical census code; retained inputs, successful evidence, owner limits and rulings preserved."}
        with getattr(self.run, "publication_lock", nullcontext()):
            directory.mkdir(parents=True, exist_ok=False, mode=0o700)
            for name, body in candidate.items():
                (directory / name).write_bytes(body)
            (directory / CHECK_NAME).write_bytes(check)
            atomic_json(directory / "activation.json", manifest)
            if not private:
                with self.run.record_lock:
                    self.run.public_paths.update(relative + "/" + name for name in [*candidate, CHECK_NAME, "activation.json"])
        if private:
            self.run.publish_requested.set()
        else:
            self.run.publish()
        if self.run.cancelled():
            raise InterruptedError("Verified correction is retained; the census is stopping.")
        if not self._activate(relative + "/activation.json"):
            raise ValueError("Verified correction is incompatible with this installed census.")
        return relative + "/activation.json"

    def _task(self, source, stage, revision):
        return {"id": f"census:{self.snapshot}:{stage}:row-{int(source['row']):02d}", "revision": stage + ":" + revision,
                "argv": [sys.executable, str(Path(__file__).with_name("substancenet_execution_census.py")),
                         "--repo", str(self.repository)]}

    def _continuation_seed(self, packet, selected, revision):
        """Reuse work retained by a compatible partial packet in the next checkout."""
        selected_rows = {int(source["row"]) for source, _, _ in selected}
        references = []
        with self._lock:
            for cause in packet["cause_keys"]:
                record = self.policy.attempts.get(cause, {})
                for previous in [record, *reversed(record.get("superseded_attempts", []))]:
                    reference = previous.get("partial_activation")
                    active = self._activation_manifests.get(reference)
                    if (active and active["parent_revision"] == revision
                            and selected_rows.issubset(set(active.get("unfinished_rows", [])))):
                        references.append(active)
                        break
        return references[-1] if references else None

    def _cause(self, source, failure, stage, revision):
        task = self._task(source, stage, revision)
        family, _ = _command_family(task)
        diagnostic = _stable_diagnostic({**failure, "id": task["id"]})
        return _digest([family, diagnostic])

    def _register_retry(self, key, rows, stage, packet=None, reused=False):
        with self._lock:
            expected = {}
            for row in rows:
                active = self._active.get((int(row), stage)) if stage in {"A", "B"} else self._analysis_active
                expected[int(row)] = active["sha256"] if active else self.base_sha256
            # A later checked correction carries the same unfinished target
            # forward. Its predecessor must not strand the row after the newer
            # invocation terminates, nor be called failed when it is cancelled.
            for pending in self._pending_retries.values():
                if pending["stage"] != stage:
                    continue
                for row in set(rows) & (set(pending["rows"]) - set(pending["finished_rows"])):
                    pending.setdefault("expected_revisions", {})[row] = expected[row]
                    pending.setdefault("invocations", {}).pop(row, None)
                    pending.setdefault("superseded_by", {})[row] = key
            self._pending_retries[key] = {"packet": packet, "stage": stage, "rows": list(rows),
                                          "finished_rows": [], "reused": reused,
                                          "expected_revisions": expected, "invocations": {}}
            if stage in {"C", "D", "E", "F"} and self._work_targets_context:
                self._pending_retries[key]["work_targets"] = {
                    event["work_id"]: {"input_signature": event.get("input_signature"), "reader_revision": expected.get(0),
                                       "invocation_id": None, "finished": False}
                    for event in self._work_targets_context}
                for earlier_key, earlier in self._pending_retries.items():
                    if earlier_key == key:
                        continue
                    for work_id in self._pending_retries[key]["work_targets"]:
                        target = earlier.get("work_targets", {}).get(work_id)
                        if target and not target.get("finished"):
                            target.update(reader_revision=expected.get(0), invocation_id=None, superseded_by=key)
            for row in rows:
                self._external_dependencies.pop((int(row), stage), None)
        with self.run.record_lock:
            for row in rows:
                if row in self.run.sources:
                    self.run.sources[row]["repair"] = {"state": "ready", "message": "Checked worker correction is ready for the next invocation.",
                                                      "updated_utc": utc_now()}

    def retry_dispatched(self, source, stage, invocation_id, reader_revision):
        """Bind a checked target to the actual invocation that is about to run."""
        row, matched = int(source["row"]), False
        with self._lock:
            for pending in self._pending_retries.values():
                if (pending["stage"] == stage and row in pending["rows"]
                        and row not in pending.get("finished_rows", [])
                        and pending.get("expected_revisions", {}).get(row) == reader_revision):
                    pending.setdefault("invocations", {})[row] = invocation_id
                    matched = True
        if matched:
            message = f"Checked stage {stage} correction is running for row {row}; its result is pending."
            with self.run.record_lock:
                self.run.sources[row]["repair"] = {"state": "retrying", "message": message,
                    "invocation_id": invocation_id, "reader_revision": reader_revision, "updated_utc": utc_now()}
            self._status("retrying", message)

    def _clear_disposition(self, rows, stage):
        with self._lock:
            for row in rows:
                self._external_dependencies.pop((row, stage), None)
        with self.run.record_lock:
            for row in rows:
                if row in self.run.sources:
                    self.run.sources[row].pop("repair", None)
            for issue in self.run.issues:
                if issue.get("row") in rows and issue.get("kind") == "repair" and not issue.get("resolved_utc"):
                    issue.update(resolved_utc=utc_now(), resolution="The source completed; the repair attention item is resolved.")

    def _finish_packet(self, packet, state, message):
        if packet:
            with self._lock:
                self.policy.finish(packet, state, message)

    def _record_disposition(self, entries, stage, state, message):
        """Make an unresolved dependency visible immediately, without stopping peers."""
        text = redact(str(message))[:4000]
        detail = {"state": state, "message": text, "updated_utc": utc_now(),
                  "owner_action_required": state in {"waiting_credentials", "waiting_budget", "waiting_limit", "waiting_owner"}}
        rows = [int(source["row"]) for source, _, _ in entries]
        with self._lock:
            for row in rows:
                if state in {"pending", "ready", "continuation_pending"}:
                    self._external_dependencies.pop((row, stage), None)
                else:
                    self._external_dependencies[(row, stage)] = {"row": row, "stage": stage, **detail}
        with self.run.record_lock:
            for row in rows:
                if row in self.run.sources:
                    self.run.sources[row]["repair"] = dict(detail)
            existing = [issue for issue in self.run.issues if issue.get("row") in rows and not issue.get("resolved_utc")]
            for issue in existing:
                issue["next_action"] = text
        missing = [row for row in rows if not any(issue.get("row") == row for issue in existing)]
        for row in missing:
            self.run.record_issue("repair", "Repair needs attention: " + text, row or None, next_action=text)
        self.run.publish_requested.set()

    def _reuse_corrections(self, entries, stage):
        """Apply a checked shared-cause correction to later failures without a model call."""
        if stage not in {"A", "B"}:
            return []
        groups = {}
        for source, failure, current in entries:
            revision = current["sha256"] if current else self.base_sha256
            cause = self._cause(source, failure, stage, revision)
            with self._lock:
                correction = self._corrections_by_cause.get(cause)
            if correction and correction["sha256"] != revision and correction["parent_revision"] == revision:
                group = groups.setdefault(correction["manifest"], {"active": correction, "entries": [], "causes": set()})
                group["entries"].append((source, failure, current))
                group["causes"].add(cause)
        retries = []
        for original, group in groups.items():
            active = group["active"]
            targets = [{"row": int(source["row"]), "stage": stage} for source, _, _ in group["entries"]]
            key = "binding-" + _digest([original, targets])[:24]
            private = bool(getattr(self.run.args, "no_publish", False)) or Path(original).is_absolute()
            relative = (self.state_directory / "census/local-repairs/bindings" / (key + ".json")).resolve().as_posix() if private else (Path(original).parent / (key + ".json")).as_posix()
            binding = {"version": REPAIR_VERSION, "snapshot": self.snapshot, "run_id": self.run_id,
                       "evidence_contract": CENSUS_EVIDENCE_VERSION, "created_utc": utc_now(), "runtime_base_sha256": self.base_sha256,
                       "activation_manifest": original, "module_sha256": active["sha256"],
                       "targets": targets, "cause_keys": sorted(group["causes"]),
                       "reason": "Reuse a checked correction for the same cause and input code revision; no model call."}
            with getattr(self.run, "publication_lock", nullcontext()):
                path = self.repository / relative
                if path.exists():
                    saved = json.loads(self._activation_bytes(relative))
                    if any(saved.get(field) != binding[field] for field in ("activation_manifest", "targets", "module_sha256", "cause_keys")):
                        raise ValueError("Existing correction binding has different targets or code.")
                else:
                    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    atomic_json(path, binding)
                if not private:
                    with self.run.record_lock:
                        self.run.public_paths.add(relative)
            if private:
                self.run.publish_requested.set()
            else:
                self.run.publish()
            if self.run.cancelled():
                return retries
            if not self._activate_binding(relative):
                raise ValueError("Shared-cause correction binding is incompatible with this census.")
            rows = [target["row"] for target in targets]
            self._register_retry(key, rows, stage, reused=True)
            retries.extend(source for source, _, _ in group["entries"])
            self._status("reusing", f"Reusing a checked stage {stage} correction for rows {', '.join(map(str, rows))}; no model call.",
                         activation=original, binding=relative)
        return retries

    def _repair(self, entries, stage):
        # Reuse costs no model tokens and remains available when the model budget
        # is exhausted. Publication is independent of checked local activation.
        if not self.run.cancelled():
            try:
                reused = self._reuse_corrections(entries, stage)
            except Exception as error:
                message = f"Cannot bind a checked shared-cause correction: {type(error).__name__}: {error}"
                self._status("held", message)
                self._record_disposition(entries, stage, "held", message)
                return []
            if reused:
                return reused
        hold = self._preflight()
        if hold:
            self._status(*hold)
            self._record_disposition(entries, stage, *hold)
            return []
        groups = {}
        for entry in entries:
            active = entry[2]
            revision = active["sha256"] if active else self.base_sha256
            groups.setdefault(revision, []).append(entry)
        packet, selected, revision = None, [], ""
        for revision, group in groups.items():
            identifiers = {f"census:{self.snapshot}:{stage}:row-{int(source['row']):02d}": (source, failure, active)
                           for source, failure, active in group}
            failures = [{"id": key, "state": "failed", "message": value[1].get("message", "")} for key, value in identifiers.items()]
            tasks = [self._task(value[0], stage, revision) for value in identifiers.values()]
            with self._lock:
                packet = self.policy.select(failures, {"id": "census-" + self.snapshot, "tasks": tasks})
            if packet:
                selected = [identifiers[key] for key in packet["handled_failure_ids"]]
                break
        if not packet:
            with self._lock:
                status = self.policy.summary()
            self._status(status["state"], status["message"])
            if status["state"] in {"held", "exhausted"}:
                self._record_disposition(entries, stage, status["state"], status["message"])
            return []
        with self._lock:
            self._active_packet, self._packet_stage = packet["identifier"], stage
        label = "analysis" if stage in "CDEF" else "source rows " + ", ".join(str(item[0]["row"]) for item in selected)
        self._status("repairing", f"Repairing stage {stage}, {label}; packet {self.policy.packets_started}/{self.max_packets}.")
        try:
            active = selected[0][2]
            continuation = self._continuation_seed(packet, selected, revision)
            seed = continuation["bundle"] if continuation else active["bundle"] if active else self.base_bundle
            workspace = self._workspace(packet, seed)
            worker = self._make_worker(workspace)
            call_limit = None if self.max_model_calls is None else self.max_model_calls - self._totals()["model_calls"]
            if call_limit is not None and call_limit <= 0:
                raise RuntimeError("The shared call allowance is exhausted.")
            context = self._context(selected, packet, stage, revision, workspace)
            context.update(seed_bundle_sha256=_bundle_digest(seed), diagnostic_reader_revision=revision,
                           previous_partial_activation=continuation["manifest"] if continuation else None)
            task_id = "census-continuation-" + _digest([packet["cause_keys"], str(workspace)])[:24]
            result = worker.develop(task_id, self._owner_instructions(), context, max_calls=None)
            result["seed_module_sha256"] = _bundle_digest(seed)
            self.policy.retain_work(packet, result)
            owner_review_only = self._work_targets_context and all(event.get("kind") == "owner_instruction" for event in self._work_targets_context)
            if owner_review_only and result.get("state") == "complete" and not set(result.get("changed_paths", [])) - {CHECK_NAME} and not result.get("dependencies_changed"):
                message = str(result.get("summary", "Owner instructions reviewed; no code change was needed."))
                self._finish_packet(packet, "completed_without_retry", message)
                self._status("reviewed", message)
                return []
            if result.get("dependencies_changed") and result.get("tests_passed") and not set(result.get("changed_paths", [])) - {CHECK_NAME}:
                self._focused_check(workspace, worker.deadline)
                checkpoint_path = Path(result["continuation_path"])
                checkpoint = json.loads(checkpoint_path.read_text())
                checkpoint["dependencies_before"] = result["dependency_paths"]
                atomic_json(checkpoint_path, checkpoint)
                message = "Required reader dependencies installed privately and verified; retrying affected sources with recorded package versions."
                self._finish_packet(packet, "dependency_ready", message)
                self._register_retry(packet["identifier"], [int(source["row"]) for source, _, _ in selected], stage, packet=packet)
                self._status("activated", message, dependency_paths=result["dependency_paths"])
                return [source for source, _, _ in selected]
            partial_ready = (result.get("state") == "partial" and result.get("tests_passed")
                             and _valid_repaired_rows(result.get("repaired_source_rows")))
            if result.get("state") != "complete" and not partial_ready:
                message = str(result.get("summary", "No executable correction completed."))
                outcome = str(result.get("state", "blocked"))
                if outcome == "partial" and result.get("made_progress"):
                    outcome = "continuation_pending"
                    result["next_strategy"] = "Continue the retained changed code, address the saved diagnostic, and run the focused check."
                elif outcome in {"blocked", "partial"}:
                    owner_dependency = bool(result.get("owner_action_required") or result.get("external_dependency")) or bool(re.search(
                        r"(?i)(missing|supply|provide|expired|invalid).{0,40}(credential|api.?key|token)|"
                        r"owner.{0,35}(decision|choice|permission|approval)|scientific.{0,30}(choice|decision)|"
                        r"(new|unavailable|missing).{0,25}(source data|acquired data|input file)|"
                        r"(permission denied|access denied|access requires)|"
                        r"(budget|funds|allowance).{0,20}(exhausted|insufficient)", message))
                    outcome = "waiting_owner" if owner_dependency else "continuation_pending"
                    if not owner_dependency:
                        result["next_strategy"] = "Continue retained technical diagnosis; inspect the exact evidence and revise the previous approach instead of escalating a retry result to the owner."
                self._finish_packet(packet, outcome, message)
                self._status(outcome, message)
                self._record_disposition(selected, stage, outcome, message)
                return []
            declared_rows = result.get("repaired_source_rows", [int(item[0]["row"]) for item in selected])
            selected_rows = {int(item[0]["row"]) for item in selected}
            if not _valid_repaired_rows(declared_rows) or not set(declared_rows).issubset(selected_rows):
                raise ValueError("Repair declared source rows outside the selected diagnostic targets.")
            repaired = [item for item in selected if int(item[0]["row"]) in declared_rows]
            unfinished = [item for item in selected if int(item[0]["row"]) not in declared_rows]
            result["unfinished_source_rows"] = [int(item[0]["row"]) for item in unfinished]
            repaired_causes = {self._cause(source, failure, stage, revision) for source, failure, _ in repaired}
            verified_packet = {**packet, "cause_keys": [cause for cause in packet["cause_keys"] if cause in repaired_causes],
                               "handled_failure_ids": [self._task(item[0], stage, revision)["id"] for item in repaired]}
            if not verified_packet["cause_keys"]:
                raise ValueError("Verified source rows did not identify any selected repair cause.")
            candidate, check = self._validate_candidate(workspace, seed, result)
            self._status("checking", "Checking the worker correction against its focused reproduction.")
            verification = self._focused_check(workspace, worker.deadline)
            if check != _read_code(workspace / CHECK_NAME) or any(body != _read_code(workspace / name) for name, body in candidate.items()):
                raise ValueError("The focused check changed the code under verification.")
            activation = self._promote(verified_packet, repaired, stage, revision, candidate, check, verification, result)
            disposition = "retained privately" if getattr(self.run.args, "no_publish", False) else "committed"
            message = (f"Verified stage {stage} correction {disposition} for rows {', '.join(map(str, declared_rows))}; "
                       f"{len(unfinished)} selected sources still need work.")
            self._finish_packet(verified_packet, "activated", message)
            with self._lock:
                continued = self.policy.retain_unhandled(packet, verified_packet["cause_keys"], activation)
            if unfinished:
                remaining_message = ("Independent verified corrections are ready; this source remains queued for bounded repair continuation."
                                     if continued else "Verified corrections are retained, but the repair cause journal needs attention before continuation.")
                self._record_disposition(unfinished, stage, "pending" if continued else "held", remaining_message)
            self._register_retry(packet["identifier"], [int(item[0]["row"]) for item in repaired], stage, packet=verified_packet)
            self._status("activated", message, activation=activation)
            return [item[0] for item in repaired]
        except Exception as error:
            state = "stopped" if isinstance(error, InterruptedError) or self.run.cancelled() else "continuation_pending"
            message = redact(f"{type(error).__name__}: {error}")[:4000]
            self._finish_packet(packet, state, message)
            self._status(state, message)
            self._record_disposition(selected, stage, state, message)
            return []
        finally:
            with self._lock:
                self._active_packet, self._packet_stage = None, None

    def repair_sources(self, source_specs, stage, diagnostics=None):
        """Review a new failure/progress event in the one background repair lane.

        Explicit progress diagnostics do not change a running source to failed.
        The caller coordinates any cooperative restart after this returns; the
        old invocation continues using the reader it already obtained.
        """
        with self._development_lock:
            diagnostics = diagnostics or {}
            with self.run.record_lock:
                sources = [(copy.deepcopy(source), copy.deepcopy(self.run.sources.get(int(source["row"]), {})))
                           for source in source_specs]
            with self._lock:
                pending_rows = {row for pending in self._pending_retries.values() if pending["stage"] == stage
                                for row in pending["rows"] if row not in pending.get("finished_rows", [])}
                active = dict(self._active)
                known_revisions = {value["sha256"]: value for value in self._activation_manifests.values()}
            entries = []
            for source, target in sources:
                row = int(source["row"])
                if row in pending_rows and row not in diagnostics:
                    continue
                failure = diagnostics.get(row) or target.get("last_failure", {})
                if ((row in diagnostics or target.get("state") == "failed")
                        and failure.get("stage", stage) == stage):
                    pinned_revision = failure.get("reader_revision")
                    selected = active.get((row, stage))
                    if pinned_revision == self.base_sha256:
                        selected = None
                    elif pinned_revision in known_revisions:
                        selected = known_revisions[pinned_revision]
                    elif isinstance(pinned_revision, str) and re.fullmatch(r"[0-9a-f]{64}", pinned_revision):
                        message = "The failed invocation's reader revision is not available; preserve its diagnostic and restore that checked code before repair."
                        self._record_disposition([(source, failure, selected)], stage, "held", message)
                        continue
                    entries.append((source, copy.deepcopy(failure or target), selected))
            return self._repair(entries, stage) if entries else []

    def repair_analysis(self, failure):
        with self._development_lock:
            stage = failure.get("stage") if failure.get("stage") in set("CDEF") else "E"
            with self._lock:
                active = self._analysis_active
            return bool(self._repair([({"row": 0, "name": "Census measurements and synthesis"}, failure, active)], stage))

    def repair_work(self, events):
        """Diagnose a shared work cause or an explicit owner planning request."""
        if not events:
            return {"state": "reviewed", "work_ids": [], "message": "No work event was supplied."}
        with self._development_lock:
            first = events[0]
            stage = first.get("stage") if first.get("stage") in {"C", "D", "E", "F"} else "C"
            with self._lock:
                active = self._analysis_active
                revision = first.get("reader_revision", first.get("binding_revision"))
                if revision == self.base_sha256:
                    active = None
                else:
                    active = next((item for item in self._activation_manifests.values() if item["sha256"] == revision), active)
            failure = {**first, "stage": stage, "workflow_event_kind": first.get("kind"),
                       "work_ids": [event["work_id"] for event in events],
                       "message": first.get("message", "Workflow work requires agent review"),
                       "evidence": sorted({str(path) for event in events for path in event.get("evidence", [])})}
            self._work_targets_context = list(events)
            try:
                ready = bool(self._repair([({"row": 0, "name": "Census workflow work"}, failure, active)], stage))
            finally:
                self._work_targets_context = []
            summary = self.summary()
            owner_required = summary["state"] in {"waiting_owner", "waiting_credentials", "waiting_budget", "waiting_limit"}
            current = self._analysis_active
            return {"state": "activated" if ready else "blocked" if owner_required else "reviewed",
                    "work_ids": failure["work_ids"], "revision": current["sha256"] if current else self.base_sha256,
                    "message": summary["message"], "instructions_revision": first.get("instructions_revision"),
                    "owner_action_required": owner_required, "repair_state": summary["state"],
                    "continuation_pending": summary["state"] in {"continuation_pending", "pending_after_partial", "retry_wait", "waiting_resources"},
                    "retry_after_epoch": summary.get("retry_after_epoch")}

    def work_dispatched(self, work):
        identity = work["work_id"]
        revision = work.get("reader_revision", work.get("binding_revision"))
        with self._lock:
            for pending in self._pending_retries.values():
                target = pending.get("work_targets", {}).get(identity)
                if target and not target["finished"] and target["reader_revision"] == revision:
                    target["invocation_id"] = work.get("invocation_id")

    def after_work(self, work):
        identity = work["work_id"]
        revision = work.get("reader_revision", work.get("binding_revision"))
        successful = work.get("state") == "complete" or work.get("kind") == "completed"
        completed_packets = []
        with self._lock:
            for key, pending in list(self._pending_retries.items()):
                target = pending.get("work_targets", {}).get(identity)
                if not target or target["finished"]:
                    continue
                matches = bool(work.get("invocation_id")) and target["reader_revision"] == revision and target.get("invocation_id") == work.get("invocation_id")
                if successful and target.get("input_signature") == work.get("input_signature") or matches and work.get("state") == "failed":
                    target.update(finished=True, successful=successful)
                if all(item["finished"] for item in pending["work_targets"].values()):
                    completed_packets.append(pending)
                    self._pending_retries.pop(key)
        for pending in completed_packets:
            successful = all(item.get("successful") for item in pending["work_targets"].values())
            state = "resolved" if successful else "retry_failed"
            self._finish_packet(pending["packet"], state, "Checked workflow targets completed." if successful else "Checked workflow work still has technical failures.")
            self._status(state, "Checked workflow targets completed." if successful else "Checked workflow failures remain available for agent diagnosis.")

    def after_analysis(self, successful):
        with self._lock:
            pending = [(key, value) for key, value in self._pending_retries.items()
                       if value["stage"] in "CDEF" and not value.get("work_targets")]
            for key, _ in pending:
                self._pending_retries.pop(key, None)
        for _, value in pending:
            state = "resolved" if successful else "retry_failed"
            message = "Repaired analysis completed its operation." if successful else "Repaired analysis still has unfinished technical work."
            self._finish_packet(value["packet"], state, message)
            self._status(state, message)

    def after_retry(self, source_specs, stage, outcomes=None):
        finished = {int(source["row"]) for source in source_specs}
        outcomes = outcomes or {}
        completion = "inventory_complete" if stage == "A" else "profile_complete"
        with self.run.record_lock:
            records = {row: dict(value) for row, value in self.run.sources.items()}
        resolved = []
        intermediate = set()
        with self._lock:
            for key, pending in list(self._pending_retries.items()):
                if pending["stage"] != stage:
                    continue
                settled = set(pending["finished_rows"])
                for row in (finished & set(pending["rows"])) - settled:
                    outcome = outcomes.get(row, {})
                    matching = (outcome.get("invocation_id") is not None
                        and pending.get("invocations", {}).get(row) == outcome["invocation_id"]
                        and pending.get("expected_revisions", {}).get(row) == outcome.get("reader_revision"))
                    completed = records.get(row, {}).get(completion) and records[row].get("state") not in {"failed", "running"}
                    if completed:
                        settled.add(row)
                        if not matching:
                            pending["unused_rows"] = sorted(set(pending.get("unused_rows", [])) | {row})
                    elif matching and (outcome.get("retry_memory") or outcome.get("interrupted") or outcome.get("superseded")):
                        pending["invocations"].pop(row, None)
                        intermediate.add(row)
                    elif matching and outcome.get("terminal"):
                        settled.add(row)
                pending["finished_rows"] = sorted(settled)
                if set(pending["rows"]).issubset(pending["finished_rows"]):
                    resolved.append(pending)
                    self._pending_retries.pop(key)
        if intermediate:
            self._status("retry_pending", "Checked source retries remain pending after checkpoint/reallocation for rows " +
                         ", ".join(map(str, sorted(intermediate))) + ".")
        for pending in resolved:
            completed = [row for row in pending["rows"] if records.get(row, {}).get(completion)
                         and records[row].get("state") != "failed"]
            state = "resolved" if len(completed) == len(pending["rows"]) else "retry_failed"
            actual_retries = len(set(pending["rows"]) - set(pending.get("unused_rows", [])))
            message = (f"Stage {stage} correction targets: {len(completed)}/{len(pending['rows'])} sources complete; "
                       f"{actual_retries} actually retried, {len(pending.get('unused_rows', []))} completed before retry.")
            self._finish_packet(pending["packet"], state, message)
            self._clear_disposition(completed, stage)
            self._status(state, message)

    def discard_completed_retries(self, stage):
        """Do not reread an original invocation that finished during diagnosis."""
        completion = "inventory_complete" if stage == "A" else "profile_complete"
        with self.run.record_lock:
            completed = {int(row) for row, value in self.run.sources.items()
                         if value.get(completion) and value.get("state") not in {"failed", "running"}}
        # A diagnostic may have returned a dependency instead of a correction.
        # If the original invocation subsequently finishes, that attention item
        # is stale even though no retry packet exists.
        with self._lock:
            completed_dispositions = {row for row, recorded_stage in self._external_dependencies
                                      if recorded_stage == stage and row in completed}
        if completed_dispositions:
            self._clear_disposition(completed_dispositions, stage)
        settled = []
        with self._lock:
            for key, pending in list(self._pending_retries.items()):
                if pending["stage"] != stage:
                    continue
                unused = completed & (set(pending["rows"]) - set(pending["finished_rows"]))
                if unused:
                    pending["finished_rows"] = sorted(set(pending["finished_rows"]) | unused)
                    pending["unused_rows"] = sorted(set(pending.get("unused_rows", [])) | unused)
                if set(pending["rows"]).issubset(pending["finished_rows"]):
                    settled.append(pending)
                    self._pending_retries.pop(key)
        for pending in settled:
            message = (f"Stage {stage} source evidence completed while diagnosis was running; "
                       "retained the checked correction and skipped redundant retries.")
            self._finish_packet(pending["packet"], "completed_without_retry", message)
            self._clear_disposition(pending["rows"], stage)
            self._status("completed_without_retry", message)
        return sorted(completed)

    def pending_retry_rows(self, stage):
        """Expose unfinished checked retries so queue flag races cannot strand them."""
        with self._lock:
            return sorted({row for pending in self._pending_retries.values() if pending["stage"] == stage
                           for row in pending["rows"] if row not in pending.get("finished_rows", [])})

    def has_pending_retries(self, stage=None):
        with self._lock:
            return any(stage is None or pending["stage"] == stage for pending in self._pending_retries.values())

    def close(self):
        with self._development_lock:
            if not self._closed:
                if self._worker is not None:
                    self._worker.close()
                elif self._recovery_ledger is not None:
                    self._recovery_ledger.close()
            self._closed = True
