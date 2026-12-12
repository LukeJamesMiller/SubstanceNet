"""Bounded agent repairs for failed census inventory and native-reader work.

The existing Sol worker owns the existing spending ledger.  It edits a tiny
code-only Git checkout; the census runner publishes and activates an immutable,
tested reader only after all source workers have drained.  Completed source and
artifact receipts are never rewritten by this supervisor.
"""
from __future__ import annotations

import ast
from collections import defaultdict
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


REPAIR_VERSION = 1
CANDIDATE_NAME = "census_reader.py"
CHECK_NAME = "check_census_reader.py"
MAX_SOURCE_BYTES = 500_000
MAX_PACKET_CALLS = 12
MAX_PACKET_SECONDS = 15 * 60
REQUIRED_FUNCTIONS = {
    "discover_sources": ("repository", "snapshot"),
    "inventory_source": ("repository", "snapshot", "source", "production_root", "workspace", "emit", "cancelled"),
    "profile_source": ("repository", "snapshot", "record", "workspace", "options", "emit", "cancelled"),
}
REPAIR_INSTRUCTIONS = """CURRENT AUTHORIZED TASK: repair a census inventory/native-reader failure.
The census is already authorized. Finish a specific executable reader correction
and its focused offline check, then return completion JSON with an empty plan_path.
Only census_reader.py and check_census_reader.py in this isolated checkout may
change. Do not create a workflow plan or task overrides. The real repository,
production data, installed runtime, owner controls, spending ledger and receipts
are read-only. Do not edit files through absolute paths or outside this checkout.
No downloads, network requests, package installation, acquisition, master build,
cleanup, data rewrite, permission changes, or scientific scope decisions.

Use the supplied exact failure and relevant reader code. Read small excerpts and
make a targeted patch; do not rewrite the entire reader through a model response.
Keep the public function signatures, VERSION, successful checkpoint semantics,
sample/decoded-byte limits, cancellation and honest evidence classifications.
Never suppress an actual parser/permission error broadly, invent missing data,
mark unsuccessful work complete, disable a check, delete a receipt, or change a
cache key/version to force a pass. Distinguish bounded incomplete samples from
malformed available input. Filesystem service directories can be excluded only
with precise observed scope and a recorded exclusion; real data access errors
remain errors. Unresolved scientific choices remain explicit limitations.

Add check_census_reader.py using temporary synthetic inputs. Reproduce the
reported failure, assert the corrected result, and retain a relevant error case
where needed. No full production reads or broad suites. Run it explicitly with
the current Python interpreter. A focused passing check and changed reader are
required. If the cause needs acquisition, credentials, access changes, a core
runtime edit, or a scientific decision, return blocked with the exact dependency.
Independent source work and successful checkpoints are preserved by the runner.
"""


def _sha256(value):
    return hashlib.sha256(value).hexdigest()


def _api_key_available():
    """Availability only; credential contents are never returned or logged."""
    return bool(os.environ.get("OPENAI_API_KEY"))


def _git(repository, *arguments, binary=False):
    result = subprocess.run(
        ["git", "-C", str(repository), *arguments], capture_output=True,
        text=not binary, timeout=30,
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", "replace") if binary else result.stderr
        raise RuntimeError("Repair Git operation failed: " + redact(detail)[-1600:])
    return result.stdout if binary else result.stdout.strip()


def _read_code(path):
    path = Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("Repair source must be an ordinary bounded file: " + str(path))
    return path.read_bytes()


def _source_contract(body):
    tree = ast.parse(body)
    functions = {node.name: node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for name, parameters in REQUIRED_FUNCTIONS.items():
        node = functions.get(name)
        if node is None or isinstance(node, ast.AsyncFunctionDef):
            raise ValueError("Repair reader lacks the synchronous public API " + name)
        actual = tuple(argument.arg for argument in [*node.args.posonlyargs, *node.args.args])
        if actual != parameters or node.args.vararg or node.args.kwarg or node.args.kwonlyargs:
            raise ValueError("Repair changed the public signature of " + name)
    versions = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "VERSION" for target in node.targets):
            versions.append(ast.literal_eval(node.value))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "VERSION":
            versions.append(ast.literal_eval(node.value))
    if len(versions) != 1 or not isinstance(versions[0], str):
        raise ValueError("Repair reader must retain one literal checkpoint VERSION.")
    return versions[0]


class CensusRepairSupervisor:
    """One budgeted worker, a persistent cause journal, and committed adapters."""

    def __init__(self, run):
        self.run = run
        self.repository = Path(run.repository).resolve()
        self.state_directory = Path(run.state_directory).resolve()
        self.run_id = str(run.run_id)
        self.snapshot = str(run.args.snapshot)
        self.base_path = Path(__file__).with_name("substancenet_census_inventory.py")
        self.base_body = _read_code(self.base_path)
        self.base_sha256 = _sha256(self.base_body)
        self.cache_version = _source_contract(self.base_body)
        self.budget_usd = float(getattr(run.args, "budget_usd", 10))
        self.project_budget_usd = float(getattr(run.args, "project_budget_usd", 650))
        self.max_model_calls = int(getattr(run.args, "max_model_calls", 40))
        self.max_packets = int(getattr(run.args, "max_repair_packets", 3))
        self.packet_seconds = min(MAX_PACKET_SECONDS, float(getattr(run.args, "repair_minutes", 15)) * 60)
        self.effort = str(getattr(run.args, "reasoning_effort", "low"))
        if (not math.isfinite(self.budget_usd) or self.budget_usd < 0
                or not math.isfinite(self.project_budget_usd) or self.project_budget_usd <= 0
                or not 0 <= self.max_model_calls <= 200 or not 0 <= self.max_packets <= 3
                or not math.isfinite(self.packet_seconds) or self.packet_seconds <= 0
                or self.effort not in {"low", "medium", "high"}):
            raise ValueError("Invalid census repair budget, call limit, packet limit, effort, or deadline.")
        self.policy = RepairPolicy(self.state_directory, self.run_id, run.logger,
                                   retry_development=False, max_packets=self.max_packets)
        self._worker = None
        self._lock = threading.RLock()
        self._modules = {}
        self._active = {}
        self._active_packet = None
        self._packet_stage = None
        self._pending_retry = None
        self._state = "available"
        self._message = "Census reader failures can receive a bounded agent repair after source workers finish."
        self._activation_holds = []
        self._closed = False
        self._ledger_error = None
        try:
            self._prior_calls = self._ledger_calls()
        except (OSError, sqlite3.Error, ValueError) as error:
            self._prior_calls = 0
            self._ledger_error = "Cannot read the existing spending ledger: " + redact(str(error))
        self._load_activations()
        if getattr(run.args, "no_development", False) or not self.budget_usd or not self.max_model_calls or not self.max_packets:
            self._state, self._message = "disabled", "Model repair is disabled by the configured development allowance."
        elif not _api_key_available():
            self._state, self._message = "unavailable", "OPENAI_API_KEY is unavailable; independent deterministic census work continues."
        elif getattr(run.args, "no_publish", False):
            self._state, self._message = "held", "New reader repair requires a local committed activation; --no-publish disables census commits."
        elif self.policy.cache_error or self._ledger_error:
            self._state, self._message = "held", self.policy.cache_error or self._ledger_error

    def _ledger_calls(self):
        path = self.state_directory / "spending.sqlite3"
        if not path.is_file():
            return 0
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as connection:
            return int(connection.execute("SELECT COUNT(*) FROM requests WHERE run_id=?", (self.run_id,)).fetchone()[0])

    def _status(self, state, message, **details):
        with self._lock:
            self._state, self._message = state, redact(message)
        self.run.logger("census_repair", state=state, message=message, **details)
        if hasattr(self.run, "publish_requested"):
            self.run.publish_requested.set()

    def _worker_event(self, event, **details):
        self.run.logger(event, **details)
        descriptions = {
            "development_start": "Agent is inspecting the failed census reader.",
            "api_start": "Agent repair is awaiting a bounded model response.",
            "api_finish": "Agent repair received its model response and recorded the charge.",
            "development_shell_start": "Agent repair is running its local code or focused check: ",
            "development_shell_finish": "Agent repair completed its local command: ",
            "development_heartbeat": "Agent repair is still running its bounded local command: ",
            "development_finish": "Agent completed its repair attempt; the correction is being evaluated.",
        }
        if event in descriptions:
            message = descriptions[event]
            if event.startswith("development_shell") or event == "development_heartbeat":
                message += redact(details.get("description", ""))[:250]
            with self._lock:
                self._message = message
            self.run.mark_progress(message, stage=self._packet_stage)

    def _totals(self):
        if self._worker is not None:
            result = dict(self._worker.totals())
            # Worker counters are process-local; existing same-run ledger calls
            # also count when a supervisor is restored with the same run ID.
            result["model_calls"] = self._prior_calls + int(result.get("model_calls", 0))
            return result
        spending = read_spending(self.state_directory, self.run_id)
        return {**spending, "model_calls": self._prior_calls,
                "remaining_usd": max(0.0, min(self.budget_usd - spending.get("run_usd", 0),
                                               self.project_budget_usd - spending.get("project_usd", 0)))}

    def summary(self):
        with self._lock:
            detail = {**self.policy.summary(), "state": self._state, "message": self._message,
                      "max_model_calls": self.max_model_calls, "packet_call_limit": MAX_PACKET_CALLS,
                      "packet_seconds": self.packet_seconds, "budget_usd": self.budget_usd,
                      "project_budget_usd": self.project_budget_usd, "model": "gpt-6.2-sol",
                      "reasoning_effort": self.effort, "active_packet": self._active_packet,
                      "activated_targets": len(self._active), "activation_holds": list(self._activation_holds)[-10:]}
        try:
            return {**detail, **self._totals()}
        except (OSError, sqlite3.Error, ValueError) as error:
            return {**detail, "model_calls": self._prior_calls,
                    "spending_error": redact(f"{type(error).__name__}: {error}")}

    def _committed(self, relative, expected=None):
        path = self.repository / relative
        if path.is_symlink() or not path.resolve().is_relative_to(self.repository):
            raise ValueError("Repair activation cannot follow a symlink outside the repository.")
        local = _read_code(path)
        committed = _git(self.repository, "show", "HEAD:" + relative, binary=True)
        if local != committed or (expected and _sha256(local) != expected):
            raise ValueError("Repair activation bytes do not match the local committed revision: " + relative)
        return local

    def _module(self, body, path):
        digest = _sha256(body)
        if digest not in self._modules:
            name = "_substancenet_census_reader_" + digest
            module = types.ModuleType(name)
            module.__file__ = str(path)
            module.__package__ = ""
            sys.modules[name] = module
            try:
                exec(compile(body, str(path), "exec"), module.__dict__)
                for function in REQUIRED_FUNCTIONS:
                    if not callable(getattr(module, function, None)):
                        raise ValueError("Repair module lacks a callable " + function)
            except BaseException:
                sys.modules.pop(name, None)
                raise
            self._modules[digest] = module
        return self._modules[digest]

    def _activate(self, relative):
        body = self._committed(relative)
        manifest = json.loads(body)
        if manifest.get("version") != REPAIR_VERSION or manifest.get("snapshot") != self.snapshot:
            return False
        if manifest.get("runtime_base_sha256") != self.base_sha256:
            return False  # A newer installed reader must not inherit an older adapter.
        parent = str(Path(relative).parent.as_posix())
        candidate_relative, check_relative = parent + "/" + CANDIDATE_NAME, parent + "/" + CHECK_NAME
        candidate = self._committed(candidate_relative, manifest["module_sha256"])
        self._committed(check_relative, manifest["check_sha256"])
        if _source_contract(candidate) != self.cache_version or not manifest.get("focused_check", {}).get("passed"):
            raise ValueError("Committed repair lacks its compatible reader contract and passing focused check.")
        targets = manifest.get("targets", [])
        if (not targets or any(not isinstance(target, dict) or type(target.get("row")) is not int
                               or target["row"] <= 0 or target.get("stage") not in {"A", "B"} for target in targets)):
            raise ValueError("Committed census repair has invalid row/stage targets.")
        # Called only during construction or after the source pool drains.
        module = self._module(candidate, self.repository / candidate_relative)
        with self._lock:
            for target in targets:
                self._active[(target["row"], target["stage"])] = {
                    "module": module, "path": self.repository / candidate_relative,
                    "sha256": manifest["module_sha256"], "manifest": relative,
                    "created_utc": manifest.get("created_utc", ""),
                }
        return True

    def _load_activations(self):
        directory = self.repository / "execution" / "census_repairs"
        pending = []
        if not directory.exists():
            return
        for path in directory.glob("*/activation.json"):
            relative = path.relative_to(self.repository).as_posix()
            try:
                manifest = json.loads(self._committed(relative))
                if manifest.get("snapshot") == self.snapshot:
                    pending.append((str(manifest.get("created_utc", "")), relative))
            except (OSError, ValueError, RuntimeError, KeyError) as error:
                self._activation_holds.append(redact(str(error)))
        for _, relative in sorted(pending):
            try:
                self._activate(relative)
            except (OSError, ValueError, RuntimeError, KeyError, SyntaxError, ImportError) as error:
                self._activation_holds.append(redact(f"{relative}: {type(error).__name__}: {error}"))

    def reader_for(self, source, stage):
        if stage not in {"A", "B"}:
            raise ValueError("Agent reader repairs apply only to census stages A and B.")
        active = self._active.get((int(source["row"]), stage))
        if active:
            module = active["module"]
        else:
            # Import the installed reader normally so its process-wide caches
            # continue to be shared by every unmodified source worker.
            import substancenet_census_inventory as module
        return getattr(module, "inventory_source" if stage == "A" else "profile_source")

    def _quiescent(self):
        with getattr(self.run, "record_lock", nullcontext()):
            return not bool(getattr(self.run, "workers", {}))

    def _preflight(self):
        if self._closed:
            return "closed", "The census repair supervisor is closed."
        if not self._quiescent():
            return "waiting", "Repair activation waits for the current source pool to drain."
        if self.run.cancelled():
            return "stopped", "No repair starts after a saved stop request or run deadline."
        if getattr(self.run.args, "no_development", False) or not self.budget_usd or not self.max_model_calls or not self.max_packets:
            return "disabled", "Model repair is disabled by the configured development allowance."
        if getattr(self.run.args, "no_publish", False):
            return "held", "New reader repair requires a local committed activation; --no-publish disables census commits."
        if self.policy.cache_error:
            return "held", self.policy.cache_error
        if self._ledger_error:
            return "held", self._ledger_error
        if self.policy.packets_started >= self.max_packets:
            return "exhausted", "The census repair packet limit for this run has been reached."
        try:
            totals = self._totals()
        except (OSError, sqlite3.Error, ValueError) as error:
            return "held", "Cannot read the existing spending ledger: " + redact(str(error))
        if totals.get("api_blocked"):
            return "held", str(totals["api_blocked"])
        if totals.get("pending_requests", 0) or totals.get("unresolved_requests", 0):
            return "held", "The shared ledger contains an unresolved model request; no additional call is admitted."
        if totals.get("model_calls", 0) >= self.max_model_calls or totals.get("remaining_usd", 0) <= 0:
            return "exhausted", "The shared model call or spending allowance is exhausted."
        if not _api_key_available():
            return "unavailable", "OPENAI_API_KEY is unavailable; independent deterministic census work continues."
        return None

    def _failure_groups(self, source_specs, stage):
        groups = defaultdict(list)
        for source in source_specs:
            row = int(source["row"])
            target = self.run.sources.get(row, {})
            failure = target.get("last_failure", {})
            if target.get("state") != "failed" or (failure.get("stage") and failure["stage"] != stage):
                continue
            active = self._active.get((row, stage))
            revision = active["sha256"] if active else self.base_sha256
            groups[revision].append((source, failure or target, active))
        return groups

    def _owner_instructions(self):
        from substancenet_run import owner_instructions
        instructions = owner_instructions(self.repository)
        overrides = getattr(self.run.publisher, "overrides", None)
        if overrides is not None:
            instructions += "\n\n" + str(overrides.instructions)
        return instructions + "\n\n" + REPAIR_INSTRUCTIONS

    def _workspace(self, packet, seed):
        directory = Path(self.run.workspace) / "repair-workspaces" / self.run_id / packet["identifier"]
        repository = directory / "code"
        # Selected cause packets cannot be repeated. An existing directory is
        # evidence of an interrupted attempt, never a reason to reset Git/data.
        repository.mkdir(parents=True, exist_ok=False)
        (repository / CANDIDATE_NAME).write_bytes(seed)
        (repository / ".gitignore").write_text("__pycache__/\n*.pyc\n", encoding="utf-8")
        _git(repository, "init", "-q")
        _git(repository, "add", "--", CANDIDATE_NAME, ".gitignore")
        _git(repository, "-c", "user.name=SubstanceNet census", "-c", "user.email=substancenet@localhost",
             "-c", "commit.gpgsign=false", "commit", "-qm", "Stage census reader for bounded repair")
        return repository

    def _context(self, entries, packet, stage, revision, workspace):
        failures = []
        for source, failure, _ in entries[:12]:
            row = int(source["row"])
            manifest = self.repository / "snapshots" / self.snapshot / f"row_{row:02d}" / "manifest.json"
            failures.append({
                "row": row, "source": str(source.get("name", ""))[:500], "stage": stage,
                "message": redact(failure.get("message", "Failed without a diagnostic."))[:6000],
                "traceback": redact(failure.get("traceback", ""))[-9000:],
                "evidence_paths": [str(manifest), str(Path(self.run.workspace) / f"row_{row:02d}"),
                                   *[redact(str(value))[:1000] for value in failure.get("evidence", [])[:8]]],
            })
        # Preserve each selected cause without allowing a many-source failure
        # to consume the worker's context with repeated traces.
        while len(json.dumps(failures, ensure_ascii=False).encode()) > 45_000 and len(failures) > 1:
            failures.pop()
        return {
            "phase": "census reader repair", "stage": stage, "snapshot": self.snapshot,
            "repository_identity": str(self.run.identity), "real_repository_read_only": str(self.repository),
            "isolated_editable_repository": str(workspace), "editable_files": [CANDIDATE_NAME, CHECK_NAME],
            "seed_module_sha256": revision, "required_checkpoint_version": self.cache_version,
            "selected_cause_keys": packet["cause_keys"], "failed_sources": failures,
            "failed_source_count": len(entries), "other_sources_preserve_completed_receipts": True,
            "python": sys.executable,
            "focused_check_command": [sys.executable, "-B", CHECK_NAME],
            "requirements": REPAIR_INSTRUCTIONS,
        }

    def _make_worker(self, workspace):
        deadline = time.monotonic() + self.packet_seconds
        if getattr(self.run, "deadline", None):
            deadline = min(deadline, self.run.deadline)
        if self._worker is None:
            self._worker = DevelopmentWorker(
                workspace, self.state_directory, self.run_id, self.run.identity,
                self._worker_event, deadline, self.run.stop_event,
                budget_usd=self.budget_usd, project_budget_usd=self.project_budget_usd,
                max_calls=max(0, self.max_model_calls - self._prior_calls),
                model="gpt-6.2-sol", effort=self.effort,
            )
        else:
            self._worker.repository = Path(workspace).resolve()
            self._worker.deadline = deadline
        return self._worker

    def _focused_check(self, workspace, deadline):
        output_path = workspace.parent / "focused-check.log"
        started = time.monotonic()
        limit = min(deadline, started + 120)
        if self.run.cancelled() or limit <= started:
            raise InterruptedError("Census stopped before validating its repaired reader.")
        environment = {"PATH": os.defpath, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
                       "PYTHONDONTWRITEBYTECODE": "1", "SUBSTANCENET_DEVELOPMENT_ONLY": "1"}
        with output_path.open("w+b") as stream:
            os.chmod(output_path, 0o600)
            process = subprocess.Popen([sys.executable, "-B", CHECK_NAME], cwd=workspace,
                                       env=environment, stdin=subprocess.DEVNULL,
                                       stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
            interrupted = False
            try:
                while process.poll() is None:
                    if self.run.cancelled() or time.monotonic() >= limit:
                        interrupted = True
                        break
                    try:
                        process.wait(timeout=0.25)
                    except subprocess.TimeoutExpired:
                        pass
            finally:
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
            raise InterruptedError("The focused repair check reached its stop request or bounded deadline.")
        if process.returncode:
            raise ValueError(f"Focused repair check failed with exit {process.returncode}: {output}")
        return {"passed": True, "exit_code": 0, "seconds": round(time.monotonic() - started, 3),
                "command": [sys.executable, "-B", CHECK_NAME], "output": output}

    def _validate_candidate(self, workspace, seed, result):
        if result.get("state") != "complete" or not result.get("tests_passed"):
            raise ValueError("Agent repair was not completed with a passing focused check: " + str(result.get("summary", "")))
        if result.get("plan_path"):
            raise ValueError("A census reader repair cannot activate a collection workflow plan.")
        candidate = _read_code(workspace / CANDIDATE_NAME)
        check = _read_code(workspace / CHECK_NAME)
        if candidate == seed:
            raise ValueError("Agent reported completion without changing the census reader.")
        if _source_contract(candidate) != self.cache_version:
            raise ValueError("Repair changed the checkpoint VERSION; completed receipts must stay compatible.")
        ast.parse(check)
        names = _git(workspace, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")
        if set(filter(None, names)) - {CANDIDATE_NAME, CHECK_NAME, ".gitignore"}:
            raise ValueError("Repair created files outside the candidate and focused check.")
        if _git(workspace, "diff", "--", ".gitignore"):
            raise ValueError("Repair changed its code-only checkout controls.")
        for path in workspace.rglob("*"):
            if ".git" not in path.relative_to(workspace).parts and path.is_symlink():
                raise ValueError("Repair workspace contains an unexpected symbolic link.")
        return candidate, check

    def _promote(self, packet, entries, stage, revision, candidate, check, verification, result):
        identifier = packet["identifier"] + "-" + _sha256(candidate)[:12]
        relative = "execution/census_repairs/" + identifier
        directory = self.repository / relative
        if not directory.resolve().is_relative_to(self.repository):
            raise ValueError("Repair publication directory resolves outside the repository.")
        targets = [{"row": int(source["row"]), "stage": stage} for source, _, _ in entries]
        manifest = {
            "version": REPAIR_VERSION, "snapshot": self.snapshot, "run_id": self.run_id,
            "created_utc": utc_now(), "packet_id": packet["identifier"], "state": "tested_for_retry",
            "runtime_base_sha256": self.base_sha256, "parent_module_sha256": revision,
            "module_sha256": _sha256(candidate), "check_sha256": _sha256(check),
            "checkpoint_version": self.cache_version, "targets": targets,
            "cause_keys": packet["cause_keys"], "focused_check": verification,
            "summary": redact(result.get("summary", ""))[:3000],
            "model": "gpt-6.2-sol", "reasoning_effort": self.effort,
            "scope": "Census inventory/native reader only; successful source/artifact receipts remain valid.",
        }
        # The publication lock prevents a background checkpoint from observing
        # half a candidate directory. Do not call run.publish while holding its
        # non-reentrant publication lock.
        with getattr(self.run, "publication_lock", nullcontext()):
            directory.mkdir(parents=True, exist_ok=False)
            (directory / CANDIDATE_NAME).write_bytes(candidate)
            (directory / CHECK_NAME).write_bytes(check)
            atomic_json(directory / "activation.json", manifest)
            with getattr(self.run, "record_lock", nullcontext()):
                self.run.public_paths.update({relative + "/" + CANDIDATE_NAME,
                                              relative + "/" + CHECK_NAME,
                                              relative + "/activation.json"})
        self.run.publish()
        if not self._quiescent() or self.run.cancelled():
            raise InterruptedError("The tested correction was preserved; activation waits for quiescent resumed census work.")
        if not self._activate(relative + "/activation.json"):
            raise ValueError("The tested reader correction is incompatible with this census runtime.")
        return relative + "/activation.json"

    def repair_sources(self, source_specs, stage):
        """Repair one new shared cause packet; return only its eligible retries."""
        if stage not in {"A", "B"}:
            self._status("held", "Automatic census repair currently covers source inventory and native readers only.")
            return []
        groups = self._failure_groups(source_specs, stage)
        if not groups:
            if self._pending_retry is not None:
                self.after_retry(source_specs, stage)
            return []
        hold = self._preflight()
        if hold:
            self._status(*hold)
            return []
        packet, entries, revision = None, [], ""
        for revision, group in groups.items():
            failures, tasks = [], []
            by_id = {}
            for source, failure, active in group:
                identifier = f"census:{self.snapshot}:{stage}:row-{int(source['row']):02d}"
                by_id[identifier] = (source, failure, active)
                failures.append({"id": identifier, "state": "failed", "message": failure.get("message", "")})
                tasks.append({"id": identifier, "revision": stage + ":" + revision,
                              "argv": [sys.executable, str(Path(__file__).with_name("substancenet_execution_census.py")),
                                       "--repo", str(self.repository), "--snapshot", self.snapshot]})
            packet = self.policy.select(failures, {"id": "census-" + self.snapshot, "tasks": tasks})
            if packet:
                entries = [by_id[identifier] for identifier in packet["handled_failure_ids"]]
                break
        if not packet:
            status = self.policy.summary()
            self._status(status["state"], status["message"])
            return []
        with self._lock:
            self._active_packet = packet["identifier"]
            self._packet_stage = stage
        self.run.state = "repairing"
        rows = ", ".join(str(source["row"]) for source, _, _ in entries)
        self._status("repairing", f"Repair packet {self.policy.packets_started}/{self.max_packets}: stage {stage}, source rows {rows}.")
        self.run.mark_progress(f"Agent is repairing the census reader for stage {stage}, rows {rows}.", stage=stage)
        try:
            active = entries[0][2]
            seed = _read_code(active["path"]) if active else self.base_body
            if _sha256(seed) != revision:
                raise ValueError("The active reader changed after the failure packet was selected.")
            workspace = self._workspace(packet, seed)
            instructions = self._owner_instructions()
            worker = self._make_worker(workspace)
            call_limit = min(MAX_PACKET_CALLS, self.max_model_calls - self._totals()["model_calls"])
            if call_limit <= 0:
                raise RuntimeError("The shared model call allowance was exhausted before development started.")
            result = worker.develop("census-" + packet["identifier"], instructions,
                                    self._context(entries, packet, stage, revision, workspace),
                                    max_calls=call_limit)
            if result.get("state") != "complete":
                message = str(result.get("summary", "No executable reader correction was completed."))
                self.policy.finish(packet, str(result.get("state", "blocked")), message)
                self._status(str(result.get("state", "blocked")), message)
                return []
            candidate, check = self._validate_candidate(workspace, seed, result)
            self.run.mark_progress("Validating the repaired reader against its focused offline check.", stage=stage)
            verification = self._focused_check(workspace, worker.deadline)
            # A test cannot rewrite the candidate after the worker attested it.
            if (candidate != _read_code(workspace / CANDIDATE_NAME)
                    or check != _read_code(workspace / CHECK_NAME)):
                raise ValueError("The focused check changed the code under validation.")
            self.run.mark_progress("Committing the tested reader correction before its failed sources resume.", stage=stage)
            activation = self._promote(packet, entries, stage, revision, candidate, check, verification, result)
            message = "Tested reader correction committed and activated; retrying stage " + stage + " for source rows " + rows + "."
            self.policy.finish(packet, "activated", message)
            self._pending_retry = {"packet": packet, "stage": stage,
                                   "rows": [int(source["row"]) for source, _, _ in entries]}
            self._status("activated", message, activation=activation)
            return [source for source, _, _ in entries]
        except Exception as error:
            state = "stopped" if isinstance(error, InterruptedError) or self.run.cancelled() else "held"
            message = redact(f"{type(error).__name__}: {error}")[:4000]
            self.policy.finish(packet, state, message)
            self._status(state, message)
            return []
        finally:
            with self._lock:
                self._active_packet = None
                self._packet_stage = None

    def after_retry(self, source_specs, stage):
        """Record the actual resumed outcome; activation alone is not success."""
        pending = self._pending_retry
        if not pending or pending["stage"] != stage:
            return
        supplied = {int(source["row"]) for source in source_specs}
        rows = pending["rows"]
        if not set(rows).issubset(supplied):
            return
        completion = "inventory_complete" if stage == "A" else "profile_complete"
        completed = [row for row in rows if self.run.sources.get(row, {}).get(completion)
                     and self.run.sources[row].get("state") != "failed"]
        failed = [row for row in rows if self.run.sources.get(row, {}).get("state") == "failed"]
        if len(completed) == len(rows):
            state, message = "resolved", f"Repaired stage {stage} completed for all {len(rows)} retried sources."
        elif failed:
            state, message = "retry_failed", (f"Repaired stage {stage}: {len(completed)}/{len(rows)} sources completed; "
                                              "remaining failures in rows " + ", ".join(map(str, failed)) + ".")
        else:
            state, message = "interrupted", (f"Repaired stage {stage}: {len(completed)}/{len(rows)} sources completed; "
                                             "unfinished work retains its checkpoints.")
        self.policy.finish(pending["packet"], state, message)
        self._pending_retry = None
        self._status(state, message)

    def close(self):
        if self._closed:
            return
        self._closed = True
        if self._worker is not None:
            self._worker.close()
