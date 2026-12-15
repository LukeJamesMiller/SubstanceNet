"""Budgeted, resumable repairs for native evidence, measurements and synthesis.

Corrections are developed in an isolated code checkout, checked with synthetic
inputs, committed, and loaded only after census workers have drained. Retained
data, owner rulings, runtime controls and the spending ledger are not editable.
"""
from __future__ import annotations

import ast
import builtins
from contextlib import nullcontext
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import threading
import time
import types

from substancenet_execution_agent import DevelopmentWorker
from substancenet_execution_repairs import RepairPolicy
from substancenet_execution_state import atomic_json, read_spending, redact, utc_now

REPAIR_VERSION = 2
CANDIDATE_NAME = "substancenet_census_inventory.py"
CHECK_NAME = "check_census_reader.py"
REPAIR_MODULES = (CANDIDATE_NAME, "substancenet_census_readers.py",
                  "substancenet_census_analysis.py", "substancenet_census_measurements.py")
MAX_SOURCE_BYTES = 500_000
MAX_PACKET_SECONDS = 15 * 60
REQUIRED_FUNCTIONS = {
    "discover_sources": ("repository", "snapshot"),
    "inventory_source": ("repository", "snapshot", "source", "production_root", "workspace", "emit", "cancelled"),
    "profile_source": ("repository", "snapshot", "record", "workspace", "options", "emit", "cancelled"),
}
ANALYSIS_FUNCTIONS = {
    "write_metadata_checkpoint": ("repository", "snapshot", "source_records", "output_directory", "run_context", "emit", "cancelled"),
    "synthesize": ("repository", "snapshot", "source_records", "output_directory", "run_context", "emit", "cancelled"),
}
REPAIR_INSTRUCTIONS = """CURRENT AUTHORIZED TASK: finish a specific technical census repair.
The permitted code modules are listed in editable_files. Repair native readers,
metadata extraction, relationships/contributions, representative measurements or
synthesis as required by the recorded failure. Add check_census_reader.py and
return completion JSON with an empty plan_path after the focused check passes.
Only the isolated checkout's listed files may change. The real repository,
production inputs, installed runtime, owner controls, receipts and spending
ledger are read-only. No acquisition, credentials, permission changes, package
installation, master construction, cleanup, data rewrite or scientific choices.

Use retained source metadata and available native structure. Preserve all fields,
units, flags, missing/suppressed distinctions and evidence references. Preserve
public function signatures, cancellation, valid completed checkpoints, and the
native-evidence-2 completion contract. An exhausted resource allowance, absent
reader, incomplete schema or failed probe is unfinished executable work, never a
completed source limitation. Missing source documentation may remain explicitly
unknown after its available evidence has actually been examined. Statistics
samples must be labeled as samples. No sample may pretend to enumerate fields
or archive members that it did not inspect. Existing originals are preserved.

Fix the actual cause. Do not weaken completion checks, hide errors, fabricate
fields/meanings/counts, relabel technical failures as source exclusions, change
owner limits, reset receipts or alter spending controls. Broaden a reader or
correct its incremental/cache behavior where needed; do not repeatedly reread
successful payloads. A repaired receipt format may identify incomplete evidence
without invalidating unrelated valid profiles. A schema/cache contract version
change requires an explicit selective migration in the repair, not forced success.

Use a small synthetic fixture that reproduces the failure and verifies retained
fields and unfinished-work semantics. No broad production validation. Run the
focused check explicitly. If the cause needs a credential, new acquired data,
owner scientific choice or an access change, return blocked with that precise
external dependency. Report incomplete technical work honestly.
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
    required = REQUIRED_FUNCTIONS if filename == CANDIDATE_NAME else ANALYSIS_FUNCTIONS if filename == "substancenet_census_analysis.py" else {}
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
    return versions[0] if versions else None


class CensusRepairPolicy(RepairPolicy):
    """Keep the shared cause journal; use the census's explicit call/packet budget."""
    def __init__(self, state_directory, run_id, logger, max_packets):
        if type(max_packets) is not int or not 0 <= max_packets <= 200:
            raise ValueError("Census repair packets must be 0–200.")
        super().__init__(state_directory, run_id, logger, retry_development=False, max_packets=min(3, max_packets))
        self.max_packets = max_packets


class CensusRepairSupervisor:
    def __init__(self, run):
        self.run = run
        self.repository = Path(run.repository).resolve()
        self.state_directory = Path(run.state_directory).resolve()
        self.run_id, self.snapshot = str(run.run_id), str(run.args.snapshot)
        self.base_path = Path(__file__).with_name(CANDIDATE_NAME)
        self.base_bundle = {name: _read_code(self.base_path.with_name(name)) for name in REPAIR_MODULES if self.base_path.with_name(name).is_file()}
        for name, body in self.base_bundle.items():
            _source_contract(body, name)
        self.base_sha256 = _bundle_digest(self.base_bundle)
        self.cache_version = _source_contract(self.base_bundle[CANDIDATE_NAME])
        self.budget_usd = float(getattr(run.args, "budget_usd", 10))
        self.project_budget_usd = float(getattr(run.args, "project_budget_usd", 650))
        self.max_model_calls = int(getattr(run.args, "max_model_calls", 40))
        requested_packets = int(getattr(run.args, "max_repair_packets", 0))
        self.max_packets = requested_packets or self.max_model_calls
        self.packet_seconds = min(MAX_PACKET_SECONDS, float(getattr(run.args, "repair_minutes", 15)) * 60)
        self.effort = str(getattr(run.args, "reasoning_effort", "low"))
        if (not math.isfinite(self.budget_usd) or self.budget_usd < 0 or not math.isfinite(self.project_budget_usd)
                or self.project_budget_usd <= 0 or not 0 <= self.max_model_calls <= 200 or not 0 <= self.max_packets <= 200
                or not math.isfinite(self.packet_seconds) or self.packet_seconds <= 0 or self.effort not in {"low", "medium", "high"}):
            raise ValueError("Invalid census repair spending, call, packet, time or effort setting.")
        self.policy = CensusRepairPolicy(self.state_directory, self.run_id, run.logger, self.max_packets)
        self._worker = None
        self._lock = threading.RLock()
        self._modules, self._active = {}, {}
        self._analysis_active = None
        self._active_packet, self._packet_stage, self._pending_retry = None, None, None
        self._state, self._message = "available", "Technical census failures can receive agent repair; independent work continues."
        self._activation_holds, self._closed, self._ledger_error = [], False, None
        try:
            self._prior_calls = self._ledger_calls()
        except (OSError, sqlite3.Error, ValueError) as error:
            self._prior_calls, self._ledger_error = 0, "Cannot read the existing spending ledger: " + redact(str(error))
        self._load_activations()
        hold = self._preflight()
        if hold:
            self._state, self._message = hold

    def _ledger_calls(self):
        path = self.state_directory / "spending.sqlite3"
        if not path.is_file():
            return 0
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as connection:
            return int(connection.execute("SELECT COUNT(*) FROM requests WHERE run_id=?", (self.run_id,)).fetchone()[0])

    def _totals(self):
        if self._worker is not None:
            result = dict(self._worker.totals())
            result["model_calls"] = self._prior_calls + int(result.get("model_calls", 0))
            return result
        spending = read_spending(self.state_directory, self.run_id)
        return {**spending, "model_calls": self._prior_calls,
                "remaining_usd": max(0., min(self.budget_usd - spending.get("run_usd", 0),
                                              self.project_budget_usd - spending.get("project_usd", 0)))}

    def _status(self, state, message, **details):
        with self._lock:
            self._state, self._message = state, redact(message)
        self.run.logger("census_repair", state=state, message=message, **details)
        self.run.publish_requested.set()

    def summary(self):
        with self._lock:
            detail = {**self.policy.summary(), "state": self._state, "message": self._message,
                      "max_model_calls": self.max_model_calls, "packet_call_limit": "min(40, remaining shared call budget)",
                      "packet_seconds": self.packet_seconds, "budget_usd": self.budget_usd, "project_budget_usd": self.project_budget_usd,
                      "model": "gpt-6.2-sol", "reasoning_effort": self.effort, "active_packet": self._active_packet,
                      "activated_targets": len(self._active) + bool(self._analysis_active), "activation_holds": self._activation_holds[-10:],
                      "editable_modules": list(self.base_bundle), "scope": "native evidence, measurements and analysis"}
        try:
            return {**detail, **self._totals()}
        except (OSError, sqlite3.Error, ValueError) as error:
            return {**detail, "model_calls": self._prior_calls, "spending_error": redact(str(error))}

    def _preflight(self):
        if self.run.cancelled():
            return "stopped", "Census stop/deadline reached; the repair queue remains unfinished."
        if getattr(self.run.args, "no_development", False) or not self.budget_usd or not self.max_model_calls or not self.max_packets:
            return "disabled", "Model repair is disabled by the configured development allowance."
        if getattr(self.run.args, "no_publish", False):
            return "held", "Repair activation requires a committed correction; --no-publish disables census commits."
        if self.policy.cache_error or self._ledger_error:
            return "held", self.policy.cache_error or self._ledger_error
        if self.policy.packets_started >= self.max_packets:
            return "exhausted", "The explicit repair packet/call ceiling was reached; unresolved work remains unfinished."
        try:
            totals = self._totals()
        except (OSError, sqlite3.Error, ValueError) as error:
            return "held", "Cannot read the existing spending ledger: " + redact(str(error))
        if totals.get("api_blocked"):
            return "held", str(totals["api_blocked"])
        if totals.get("pending_requests", 0) or totals.get("unresolved_requests", 0):
            return "held", "The shared ledger has an unresolved model request; no further charge is admitted."
        if totals.get("model_calls", 0) >= self.max_model_calls or totals.get("remaining_usd", 0) <= 0:
            return "exhausted", "The shared model-call or spending allowance is exhausted; deterministic work continues."
        if not os.environ.get("OPENAI_API_KEY"):
            return "unavailable", "OPENAI_API_KEY is unavailable; independent deterministic work continues."
        return None

    def _committed(self, relative, expected=None):
        path = self.repository / relative
        if path.is_symlink() or not path.resolve().is_relative_to(self.repository):
            raise ValueError("Repair activation must remain inside the repository.")
        local = _read_code(path)
        if local != _git(self.repository, "show", "HEAD:" + relative, binary=True) or (expected and _sha256(local) != expected):
            raise ValueError("Repair bytes do not match their committed revision: " + relative)
        return local

    def _load_bundle(self, bundle, directory):
        digest = _bundle_digest(bundle)
        if digest in self._modules:
            return self._modules[digest]
        loaded = {}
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
        for name in bundle:
            load(name)
        self._modules[digest] = loaded
        return loaded

    def _activate(self, relative):
        manifest = json.loads(self._committed(relative))
        if (manifest.get("version") != REPAIR_VERSION or manifest.get("snapshot") != self.snapshot
                or manifest.get("runtime_base_sha256") != self.base_sha256):
            return False
        parent = Path(relative).parent
        digests = manifest.get("files", {})
        if set(digests) != set(self.base_bundle) or not manifest.get("focused_check", {}).get("passed"):
            raise ValueError("Repair activation lacks its complete checked module bundle.")
        bundle = {name: self._committed((parent / name).as_posix(), digest) for name, digest in digests.items()}
        self._committed((parent / CHECK_NAME).as_posix(), manifest["check_sha256"])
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
        modules = self._load_bundle(bundle, self.repository / parent)
        activation = {"modules": modules, "bundle": bundle, "sha256": _bundle_digest(bundle), "manifest": relative}
        with self._lock:
            for target in targets:
                if target["stage"] in "AB":
                    self._active[(target["row"], target["stage"])] = activation
                else:
                    self._analysis_active = activation
        return True

    def _load_activations(self):
        pending = []
        for path in (self.repository / "execution/census_repairs").glob("*/activation.json"):
            relative = path.relative_to(self.repository).as_posix()
            try:
                manifest = json.loads(self._committed(relative))
                if manifest.get("snapshot") == self.snapshot and manifest.get("version") == REPAIR_VERSION:
                    pending.append((str(manifest.get("created_utc", "")), relative))
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                self._activation_holds.append(redact(str(error)))
        for _, relative in sorted(pending):
            try:
                self._activate(relative)
            except (OSError, ValueError, RuntimeError, KeyError, SyntaxError, ImportError) as error:
                self._activation_holds.append(redact(f"{relative}: {type(error).__name__}: {error}"))

    def reader_for(self, source, stage):
        active = self._active.get((int(source["row"]), stage))
        if active:
            module = active["modules"][CANDIDATE_NAME]
        else:
            import substancenet_census_inventory as module
        return getattr(module, "inventory_source" if stage == "A" else "profile_source")

    def analysis_for(self, name):
        if self._analysis_active:
            module = self._analysis_active["modules"]["substancenet_census_analysis.py"]
        else:
            import substancenet_census_analysis as module
        return getattr(module, name)

    def _owner_instructions(self):
        from substancenet_run import owner_instructions
        instructions = owner_instructions(self.repository)
        overrides = getattr(self.run.publisher, "overrides", None)
        if overrides is not None:
            instructions += "\n\n" + str(overrides.instructions)
        return instructions + "\n\n" + REPAIR_INSTRUCTIONS

    def _worker_event(self, event, **details):
        self.run.logger(event, **details)
        if event.startswith("development_") or event in {"api_start", "api_finish"}:
            message = "Census repair: " + event.replace("_", " ")
            if details.get("description"):
                message += " — " + redact(str(details["description"]))[:250]
            with self._lock:
                self._message = message
            self.run.mark_progress(message, stage=self._packet_stage)

    def _workspace(self, packet, seed):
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
                             "evidence_paths": [redact(str(value))[:1000] for value in evidence[:10]]})
        while len(json.dumps(failures).encode()) > 45_000 and len(failures) > 1:
            failures.pop()
        return {"phase": "census technical repair", "stage": stage, "snapshot": self.snapshot,
                "real_repository_read_only": str(self.repository), "isolated_editable_repository": str(workspace),
                "editable_files": [*self.base_bundle, CHECK_NAME], "seed_bundle_sha256": revision,
                "selected_cause_keys": packet["cause_keys"], "failures": failures, "failed_source_count": len(entries),
                "python": sys.executable, "configuration": self.run.configuration,
                "focused_check_command": [sys.executable, "-B", CHECK_NAME], "requirements": REPAIR_INSTRUCTIONS}

    def _make_worker(self, workspace):
        deadline = time.monotonic() + self.packet_seconds
        if getattr(self.run, "deadline", None):
            deadline = min(deadline, self.run.deadline)
        if self._worker is None:
            self._worker = DevelopmentWorker(workspace, self.state_directory, self.run_id, self.run.identity,
                self._worker_event, deadline, self.run.stop_event, budget_usd=self.budget_usd,
                project_budget_usd=self.project_budget_usd, max_calls=max(0, self.max_model_calls - self._prior_calls),
                model="gpt-6.2-sol", effort=self.effort)
        else:
            self._worker.repository, self._worker.deadline = Path(workspace).resolve(), deadline
        return self._worker

    def _validate_candidate(self, workspace, seed, result):
        if result.get("state") != "complete" or not result.get("tests_passed") or result.get("plan_path"):
            raise ValueError("Repair requires changed executable code, a passing focused check and no acquisition plan.")
        candidate = {name: _read_code(workspace / name) for name in seed}
        check = _read_code(workspace / CHECK_NAME)
        if candidate == seed:
            raise ValueError("Repair reported completion without changing its census modules.")
        for name, body in candidate.items():
            _source_contract(body, name)
        ast.parse(check)
        names = set(filter(None, _git(workspace, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")))
        if names - {*seed, CHECK_NAME, ".gitignore"} or _git(workspace, "diff", "--", ".gitignore"):
            raise ValueError("Repair changed files outside the authorized code modules and focused check.")
        if any(path.is_symlink() for path in workspace.rglob("*") if ".git" not in path.relative_to(workspace).parts):
            raise ValueError("Repair checkout contains a symbolic link.")
        return candidate, check

    def _focused_check(self, workspace, deadline):
        output_path = workspace.parent / "focused-check.log"
        started = time.monotonic()
        limit = min(deadline, started + 120)
        if self.run.cancelled() or limit <= started:
            raise InterruptedError("Census stopped before verifying the repair.")
        environment = {"PATH": os.defpath, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
                       "PYTHONDONTWRITEBYTECODE": "1", "SUBSTANCENET_DEVELOPMENT_ONLY": "1"}
        with output_path.open("w+b") as stream:
            os.chmod(output_path, 0o600)
            process = subprocess.Popen([sys.executable, "-B", CHECK_NAME], cwd=workspace, env=environment,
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
        output_path.write_text(output, encoding="utf-8")
        if interrupted:
            raise InterruptedError("The focused repair check reached its stop request or 120-second deadline.")
        if process.returncode:
            raise ValueError(f"Focused repair check failed with exit {process.returncode}: {output}")
        return {"passed": True, "exit_code": 0, "seconds": round(time.monotonic() - started, 3),
                "command": [sys.executable, "-B", CHECK_NAME], "output": output}

    def _promote(self, packet, entries, stage, revision, candidate, check, verification, result):
        identifier = packet["identifier"] + "-" + _bundle_digest(candidate)[:12]
        relative = "execution/census_repairs/" + identifier
        directory = self.repository / relative
        if not directory.resolve().is_relative_to(self.repository):
            raise ValueError("Repair publication directory escapes the repository.")
        manifest = {"version": REPAIR_VERSION, "snapshot": self.snapshot, "run_id": self.run_id, "created_utc": utc_now(),
                    "packet_id": packet["identifier"], "state": "tested_for_retry", "runtime_base_sha256": self.base_sha256,
                    "parent_module_sha256": revision, "module_sha256": _bundle_digest(candidate),
                    "files": {name: _sha256(body) for name, body in candidate.items()}, "check_sha256": _sha256(check),
                    "targets": [{"row": int(source["row"]), "stage": stage} for source, _, _ in entries],
                    "cause_keys": packet["cause_keys"], "focused_check": verification,
                    "summary": redact(str(result.get("summary", "")))[:3000],
                    "model": "gpt-6.2-sol", "reasoning_effort": self.effort,
                    "scope": "Technical census code; retained inputs, successful evidence, owner limits and rulings preserved."}
        with getattr(self.run, "publication_lock", nullcontext()):
            directory.mkdir(parents=True, exist_ok=False)
            for name, body in candidate.items():
                (directory / name).write_bytes(body)
            (directory / CHECK_NAME).write_bytes(check)
            atomic_json(directory / "activation.json", manifest)
            with self.run.record_lock:
                self.run.public_paths.update(relative + "/" + name for name in [*candidate, CHECK_NAME, "activation.json"])
        self.run.publish()
        if self.run.workers or self.run.cancelled():
            raise InterruptedError("Verified correction is retained; activation waits for a quiescent census.")
        if not self._activate(relative + "/activation.json"):
            raise ValueError("Verified correction is incompatible with this installed census.")
        return relative + "/activation.json"

    def _repair(self, entries, stage):
        hold = self._preflight()
        if hold:
            self._status(*hold)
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
            tasks = [{"id": key, "revision": stage + ":" + revision,
                      "argv": [sys.executable, str(Path(__file__).with_name("substancenet_execution_census.py")), "--repo", str(self.repository)]}
                     for key in identifiers]
            packet = self.policy.select(failures, {"id": "census-" + self.snapshot, "tasks": tasks})
            if packet:
                selected = [identifiers[key] for key in packet["handled_failure_ids"]]
                break
        if not packet:
            status = self.policy.summary()
            self._status(status["state"], status["message"])
            return []
        self._active_packet, self._packet_stage = packet["identifier"], stage
        self.run.state = "repairing"
        label = "analysis" if stage in "CDEF" else "source rows " + ", ".join(str(item[0]["row"]) for item in selected)
        self._status("repairing", f"Repairing stage {stage}, {label}; packet {self.policy.packets_started}/{self.max_packets}.")
        self.run.mark_progress(f"Agent is repairing census stage {stage}, {label}.", stage=stage)
        try:
            active = selected[0][2]
            seed = active["bundle"] if active else self.base_bundle
            workspace = self._workspace(packet, seed)
            worker = self._make_worker(workspace)
            call_limit = min(40, self.max_model_calls - self._totals()["model_calls"])
            if call_limit <= 0:
                raise RuntimeError("The shared call allowance is exhausted.")
            result = worker.develop("census-" + packet["identifier"], self._owner_instructions(),
                                    self._context(selected, packet, stage, revision, workspace), max_calls=call_limit)
            if result.get("state") != "complete":
                message = str(result.get("summary", "No executable correction completed."))
                self.policy.finish(packet, str(result.get("state", "blocked")), message)
                self._status(str(result.get("state", "blocked")), message)
                return []
            candidate, check = self._validate_candidate(workspace, seed, result)
            self.run.mark_progress("Checking the correction against its synthetic reproduction.", stage=stage)
            verification = self._focused_check(workspace, worker.deadline)
            if check != _read_code(workspace / CHECK_NAME) or any(body != _read_code(workspace / name) for name, body in candidate.items()):
                raise ValueError("The focused check changed the code under verification.")
            activation = self._promote(packet, selected, stage, revision, candidate, check, verification, result)
            message = f"Verified stage {stage} correction committed and activated; retrying {label}."
            self.policy.finish(packet, "activated", message)
            self._pending_retry = {"packet": packet, "stage": stage, "rows": [int(item[0]["row"]) for item in selected]}
            self._status("activated", message, activation=activation)
            return [item[0] for item in selected]
        except Exception as error:
            state = "stopped" if isinstance(error, InterruptedError) or self.run.cancelled() else "held"
            message = redact(f"{type(error).__name__}: {error}")[:4000]
            self.policy.finish(packet, state, message)
            self._status(state, message)
            return []
        finally:
            self._active_packet, self._packet_stage = None, None

    def repair_sources(self, source_specs, stage):
        entries = []
        for source in source_specs:
            row = int(source["row"])
            target = self.run.sources.get(row, {})
            failure = target.get("last_failure", {})
            if target.get("state") == "failed" and failure.get("stage", stage) == stage:
                entries.append((source, failure or target, self._active.get((row, stage))))
        return self._repair(entries, stage) if entries else []

    def repair_analysis(self, failure):
        stage = failure.get("stage") if failure.get("stage") in set("CDEF") else "E"
        return bool(self._repair([({"row": 0, "name": "Census measurements and synthesis"}, failure, self._analysis_active)], stage))

    def after_analysis(self, successful):
        pending = self._pending_retry
        if not pending or pending["stage"] not in "CDEF":
            return
        state = "resolved" if successful else "retry_failed"
        message = "Repaired analysis completed its operation." if successful else "Repaired analysis still has unfinished technical work."
        self.policy.finish(pending["packet"], state, message)
        self._pending_retry = None
        self._status(state, message)

    def after_retry(self, source_specs, stage):
        pending = self._pending_retry
        if not pending or pending["stage"] != stage:
            return
        completion = "inventory_complete" if stage == "A" else "profile_complete"
        completed = [row for row in pending["rows"] if self.run.sources.get(row, {}).get(completion)
                     and self.run.sources[row].get("state") != "failed"]
        state = "resolved" if len(completed) == len(pending["rows"]) else "retry_failed"
        message = f"Repaired stage {stage}: {len(completed)}/{len(pending['rows'])} sources completed; unfinished work remains explicit."
        self.policy.finish(pending["packet"], state, message)
        self._pending_retry = None
        self._status(state, message)

    def close(self):
        if not self._closed and self._worker is not None:
            self._worker.close()
        self._closed = True
