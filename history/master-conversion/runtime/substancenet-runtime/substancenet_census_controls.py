"""Live owner direction for the census; no model call is needed to apply controls.

Fetched OVERRIDES.md and owner answers in QUESTIONS.md are the shared interface.
Explicit local controls take precedence until the owner clears them. Credentials
are loaded only from the private runtime directory and never rendered publicly.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import uuid

QUESTION_START = "<!-- substancenet-census-questions:start -->"
QUESTION_BEGIN = QUESTION_START
QUESTION_END = "<!-- substancenet-census-questions:end -->"
SUPPORTED_CREDENTIALS = {"OPENAI_API_KEY", "SUBSTANCENET_RELEASE_TOKEN", "GITHUB_TOKEN", "GH_TOKEN", "GITHUB_API_TOKEN"}
DEFAULT_SETTINGS = {"action": "run", "workers": "auto", "max_workers": 8,
                    "budget_usd": 10.0, "project_budget_usd": 650.0,
                    "max_model_calls": None, "max_repair_packets": None, "repair_minutes": None,
                    "worker_stall_seconds": 300.0, "controls_seconds": 15.0,
                    "reserve_gb": 5.0, "profile_read_gib": 0.0, "metadata_max_mib": 0.0,
                    "sample_rows": 1000, "sample_bytes": 2097152, "probe_read_mib": 0.0,
                    "probe_minutes": 0.0, "max_probes": 0, "shell_seconds": 30.0,
                    "github_seconds": 300.0, "reasoning_effort": "low",
                    "repair_shell_seconds": 120.0, "repair_request_seconds": 120.0,
                    "repair_max_input_bytes": 120000, "repair_max_output_tokens": 5000}
ALIASES = {"run_budget_usd": "budget_usd", "run_budget": "budget_usd", "project_budget": "project_budget_usd",
           "run_spending_usd": "budget_usd", "project_spending_usd": "project_budget_usd",
           "repair_model_calls": "max_model_calls", "repair_packets": "max_repair_packets",
           "repair_attempt_minutes": "repair_minutes", "diagnostic_interval_seconds": "worker_stall_seconds",
           "control_poll_seconds": "controls_seconds", "worker_ceiling": "max_workers"}
OPTIONAL_LIMITS = {"max_model_calls", "max_repair_packets", "repair_minutes"}
INTEGER_SETTINGS = {"max_workers", "max_model_calls", "max_repair_packets", "sample_rows", "sample_bytes", "max_probes", "repair_max_input_bytes", "repair_max_output_tokens"}
POSITIVE_SETTINGS = {"max_workers", "project_budget_usd", "sample_rows", "sample_bytes", "shell_seconds", "github_seconds", "controls_seconds", "repair_shell_seconds", "repair_request_seconds", "repair_max_input_bytes", "repair_max_output_tokens", "repair_minutes"}
TOKEN_PATTERN = re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,})\b")


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def _secret_values():
    return [value for name, value in os.environ.items() if len(value) >= 8 and re.search(r"KEY|TOKEN|PASSWORD|SECRET|CREDENTIAL", name, re.I)]


def safe_text(value):
    text = str(value)
    for secret in sorted(_secret_values(), key=len, reverse=True):
        text = text.replace(secret, "[REDACTED]")
    return TOKEN_PATTERN.sub("[REDACTED]", text)


def _reject_credentials(text, label):
    if TOKEN_PATTERN.search(text) or any(secret in text for secret in _secret_values()):
        raise ValueError(label + " contains a credential value; use its environment-variable name and the private credentials command.")


def _atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(prefix=".controls-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            os.fchmod(stream.fileno(), 0o600)
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _read_json(path, default):
    path = Path(path)
    if not path.exists():
        return default
    if path.is_symlink() or not path.is_file():
        raise ValueError(path.name + " must be an ordinary file.")
    return json.loads(path.read_text(encoding="utf-8"))


@contextmanager
def controls_lock(state_directory):
    directory = Path(state_directory) / "census"
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / "controls.lock"
    if path.is_symlink():
        raise ValueError("The controls lock must be an ordinary file.")
    with path.open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def setting_name(name):
    normalized = re.sub(r"[\s-]+", "_", str(name).strip().strip("`").casefold())
    return ALIASES.get(normalized, normalized)


def parse_setting(name, value):
    name = setting_name(name)
    if name not in DEFAULT_SETTINGS:
        raise ValueError("Unknown census setting: " + safe_text(name))
    if isinstance(value, str):
        value = value.strip().strip("`")
    if name in OPTIONAL_LIMITS and (value is None or str(value).casefold() in {"none", "unlimited", "no limit"}):
        return name, None
    if name == "action":
        value = str(value).casefold()
        value = "run" if value == "resume" else value
        if value not in {"run", "pause", "stop"}:
            raise ValueError("action must be run, pause, or stop.")
        return name, value
    if name == "workers":
        if str(value).casefold() == "auto":
            return name, "auto"
        if not re.fullmatch(r"[1-9][0-9]*", str(value)):
            raise ValueError("workers must be auto or a positive integer.")
        return name, int(value)
    if name == "reasoning_effort":
        value = str(value).casefold()
        if value not in {"low", "medium", "high"}:
            raise ValueError("reasoning_effort must be low, medium, or high.")
        return name, value
    try:
        if isinstance(value, bool):
            raise ValueError()
        number = float(value)
        if not math.isfinite(number) or number < 0 or (name in POSITIVE_SETTINGS and number <= 0):
            raise ValueError()
        if name in INTEGER_SETTINGS:
            if not number.is_integer():
                raise ValueError()
            number = int(number)
        return name, number
    except (TypeError, ValueError, OverflowError):
        raise ValueError(name + " must be " + ("a positive" if name in POSITIVE_SETTINGS else "a nonnegative")
                         + (" integer." if name in INTEGER_SETTINGS else " finite number.")) from None


def parse_overrides(markdown):
    """Return runtime settings and prose without changing legacy incident rules."""
    _reject_credentials(markdown, "OVERRIDES.md")
    settings, instructions, section, seen_sections = {}, [], None, set()
    for raw in markdown.splitlines():
        stripped = raw.strip()
        if stripped.casefold() in {"## supervisor settings", "## instructions"}:
            section = stripped.casefold()
            if section in seen_sections:
                raise ValueError("OVERRIDES.md repeats " + stripped + ".")
            seen_sections.add(section)
            continue
        if section == "## instructions":
            instructions.append(raw)
            continue
        if section != "## supervisor settings" or not stripped:
            continue
        if not stripped.startswith("|") or not stripped.endswith("|"):
            raise ValueError("Use a two-column Setting/Value table under Supervisor Settings.")
        cells = [cell.strip().strip("`") for cell in stripped[1:-1].split("|")]
        if len(cells) != 2:
            raise ValueError("Each Supervisor Settings row requires two columns.")
        if [cell.casefold() for cell in cells] == ["setting", "value"] or all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        if cells[0].casefold() == "acknowledged credential incidents":
            continue
        name, value = parse_setting(*cells)
        if name in settings:
            raise ValueError("OVERRIDES.md repeats setting " + name + ".")
        settings[name] = value
    return settings, "\n".join(instructions).strip()


def install_legacy_override_parser():
    """Let the existing incident checker coexist with the new runtime table.

    It retains the original incident parser and all credential/history checks.
    The new controls parser reports invalid runtime edits and keeps the prior
    valid controls; malformed runtime rows therefore cannot kill all work.
    """
    module = importlib.import_module("substancenet_overrides")
    if getattr(module.parse_overrides, "_census_live_controls", False):
        return
    original = module.parse_overrides

    def legacy(markdown):
        settings, instructions, section = [], [], None
        for raw in markdown.splitlines():
            line = raw.strip()
            if line.casefold() in {"## supervisor settings", "## instructions"}:
                section = line.casefold()
                continue
            if section == "## instructions":
                instructions.append(raw)
            elif section == "## supervisor settings" and line.startswith("|"):
                cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
                if cells and cells[0].casefold() == "acknowledged credential incidents":
                    settings.append(raw)
        minimal = "# User Overrides\n\n## Supervisor Settings\n| Setting | Value |\n|---|---|\n" + "\n".join(settings)
        minimal += "\n\n## Instructions\n" + "\n".join(instructions)
        return original(minimal)

    legacy._census_live_controls = True
    module.parse_overrides = legacy


def _question_answers(markdown):
    answers, current, capture, buffer = {}, None, False, []

    def finish():
        if current and capture:
            value = "\n".join(buffer).strip()
            if value and value.casefold() not in {"pending", "awaiting owner", "(enter answer here)"}:
                answers[current] = value

    for line in markdown.splitlines():
        heading = re.match(r"^#{2,6}\s+(Q-\d{3,})\b", line)
        if heading:
            finish()
            current, capture, buffer = heading.group(1), False, []
            continue
        answer = re.match(r"^\s*(?:\*\*)?(?:Owner answer|Answer|Decision)(?:\*\*)?\s*:(?:\*\*)?\s*(.*)$", line, re.I)
        if current and answer:
            finish()
            capture, buffer = True, [answer.group(1)]
            continue
        if capture and (line.startswith("#") or line.startswith("<!--") or re.match(r"^\s*(?:\*\*)?(?:Status|Applied|Resolution|Reason)(?:\*\*)?\s*:", line, re.I)):
            finish()
            capture, buffer = False, []
        elif capture:
            buffer.append(line)
    finish()
    for value in answers.values():
        _reject_credentials(value, "A question answer")
    return answers


def _master_question_answers(markdown):
    """Read the same visible owner fields for the control poll and the queue."""
    from substancenet_master_reporting import _question_lines
    visible = "".join(line for _, line in _question_lines(markdown))
    # Preserve the answer boundary even when a comment spans multiple lines.
    visible = re.sub(r"<!--.*?-->", "\n<!-- -->\n", visible, flags=re.S)
    return _question_answers(visible)


def question_setting_assignments(answers):
    """Read only explicit NAME=VALUE lines from actual owner answers.

    Neither question wording nor suggested answers grant an allowance. Two
    conflicting current answers must be clarified instead of silently choosing
    a larger budget. Ordinary prose remains available to the repair agent.
    """
    settings, sources = {}, {}
    for identifier, answer in sorted(answers.items()):
        for line in answer.splitlines():
            if line.strip().startswith("```"):
                continue
            for statement in line.split(";"):
                statement = re.sub(r"^\s*[-*]\s+", "", statement).strip().strip("`")
                match = re.fullmatch(r"(?:set\s+)?([A-Za-z][A-Za-z0-9_-]*)\s*=\s*(.+)", statement, re.I)
                if not match:
                    continue
                try:
                    name, value = parse_setting(match.group(1), match.group(2))
                except ValueError as error:
                    raise ValueError(identifier + " setting assignment: " + str(error)) from None
                if name in settings and settings[name] != value:
                    raise ValueError("Conflicting explicit assignments for " + name + " in "
                                     + sources[name] + " and " + identifier + "; edit or clear the conflicting answer.")
                settings[name], sources[name] = value, identifier
    return settings, sources


def update_owner_directions(previous, table, remote_answers, local_answers):
    """Apply newly observed owner directions without replaying old answers.

    The table and answers are commands only when their relevant value changes.
    Previously answered questions remain history after a newer direction. Local
    set fields are applied separately and remain pinned until explicitly clear.
    """
    state = json.loads(json.dumps(previous or {}))
    fields = state.setdefault("fields", {})
    errors = state.setdefault("errors", {})
    pending_fields = state.setdefault("pending_fields", {})
    seen_table = state.get("seen_table", {})
    events = {}
    absent = object()
    for name in set(table) | set(seen_table):
        if table.get(name, absent) != seen_table.get(name, absent):
            events.setdefault(name, []).append({"source": "remote_table", "value": table.get(name), "clear": name not in table})
    # A local answer replaces the remote answer for the same question.
    remote_answers = {identifier: value for identifier, value in remote_answers.items() if identifier not in local_answers}
    answer_collections = {"remote_answer": remote_answers, "local_answer": local_answers}
    changed_answers = set()
    for source, answers in (("remote_answer", remote_answers), ("local_answer", local_answers)):
        seen = state.get("seen_" + source, {})
        for identifier in sorted(set(answers) | set(seen)):
            value = answers.get(identifier, "")
            if value == seen.get(identifier, ""):
                continue
            changed_answers.add((source, identifier))
            error_key = source + ":" + identifier
            try:
                assignments, _ = question_setting_assignments({identifier: value})
                errors.pop(error_key, None)
            except ValueError as error:
                errors[error_key] = str(error) + " Last valid values remain active."
                continue
            for name, record in fields.items():
                same_answer = record.get("question") == identifier and record.get("source") in {"remote_answer", "local_answer"}
                if same_answer and name not in assignments:
                    events.setdefault(name, []).append({"source": source, "question": identifier,
                        "value": table.get(name), "clear": name not in table, "released_assignment": True})
            for name, setting in assignments.items():
                events.setdefault(name, []).append({"source": source, "question": identifier, "value": setting})
        state["seen_" + source] = dict(answers)
    # If an owner clears or corrects one side of a previously simultaneous
    # conflict, reconsider that conflict without replaying unrelated history.
    for name, pending in list(pending_fields.items()):
        if name in events or not any((item["source"], item.get("question")) in changed_answers for item in pending):
            continue
        remaining = []
        for item in pending:
            source, identifier = item["source"], item.get("question")
            if source == "remote_table":
                if name in table:
                    remaining.append({"source": source, "value": table[name]})
            else:
                try:
                    assignments, _ = question_setting_assignments({identifier: answer_collections[source].get(identifier, "")})
                except ValueError:
                    continue
                if name in assignments:
                    remaining.append({"source": source, "question": identifier, "value": assignments[name]})
        if remaining:
            events[name] = remaining
        else:
            pending_fields.pop(name, None)
            errors.pop("field:" + name, None)
    for name, changes in events.items():
        # A direct local answer arriving with a remote fetch has precedence in
        # that observation. Future owner changes can supersede it normally.
        local_changes = [change for change in changes if change["source"] == "local_answer"]
        considered = local_changes or changes
        signatures = {(change.get("clear", False), json.dumps(change.get("value"), sort_keys=True)) for change in considered}
        error_key = "field:" + name
        if len(signatures) > 1:
            sources = ", ".join(change.get("question", "OVERRIDES.md") for change in considered)
            errors[error_key] = "Conflicting newly changed assignments for " + name + " in " + sources + "; the prior value remains active."
            pending_fields[name] = considered
            if name not in fields and name in table:
                # On the first observation there may be no prior applied
                # value. An explicit table setting, especially a zero
                # spending allowance, must not fall back to a looser launch
                # default merely because an answer is ambiguous.
                fields[name] = {"source": "remote_table", "value": table[name], "observed_utc": utc_now()}
            continue
        errors.pop(error_key, None)
        pending_fields.pop(name, None)
        change = considered[-1]
        if change.get("clear"):
            fields.pop(name, None)
        else:
            if change.get("released_assignment"):
                change = {"source": "remote_table", "value": change["value"]}
            fields[name] = {**change, "observed_utc": utc_now()}
    state["seen_table"] = dict(table)
    return state


def update_local_controls(state_directory, *, settings=None, clear=None, instructions=None, answer=None,
                          retain_unreviewed=False):
    directory = Path(state_directory) / "census"
    with controls_lock(state_directory):
        path = directory / "owner-controls.json"
        document = _read_json(path, {"version": 1, "settings": {}, "answers": {}})
        if document.get("version") != 1 or not isinstance(document.get("settings"), dict) or not isinstance(document.get("answers", {}), dict):
            raise ValueError("The private owner-controls.json file is malformed; it was preserved.")
        receipt = uuid.uuid4().hex
        for name, value in (settings or {}).items():
            key, parsed = parse_setting(name, value)
            document["settings"][key] = parsed
        if clear == "all":
            document["settings"], document["answers"] = {}, {}
            for name in ("instructions", "instruction_revision", "earlier_instructions", "answer_revisions"):
                document.pop(name, None)
        elif clear:
            document["settings"].pop(setting_name(clear), None)
        if instructions is not None:
            _reject_credentials(instructions, "Local instructions")
            old = document.get("instruction_revision")
            earlier = document.pop("earlier_instructions", [])
            if retain_unreviewed and old and document.get("instructions") and instructions.strip():
                review = _read_json(directory / "instructions-applied.json", {})
                if review.get("instruction_revision") != old:
                    document["earlier_instructions"] = [*earlier, [old, document["instructions"]]]
            document["instruction_revision"] = receipt
            document["instructions"] = instructions
        if answer is not None:
            identifier, value = answer
            if not re.fullmatch(r"Q-\d{3,}", identifier):
                raise ValueError("Use a question identifier such as Q-045.")
            _reject_credentials(value, "A question answer")
            document.setdefault("answers", {})[identifier] = value
            document.setdefault("answer_revisions", {})[identifier] = receipt
        document.update(revision=receipt, updated_utc=utc_now())
        _atomic_json(path, document)
        return {"revision": document["revision"], "path": str(path)}


def update_private_credential(state_directory, name, value):
    if name not in SUPPORTED_CREDENTIALS:
        raise ValueError("Supported credential names: " + ", ".join(sorted(SUPPORTED_CREDENTIALS)))
    value = value.strip()
    if name == "OPENAI_API_KEY" and value.startswith(("ghp_", "github_pat_")):
        raise ValueError("OPENAI_API_KEY requires an OpenAI credential, not a GitHub token.")
    with controls_lock(state_directory):
        path = Path(state_directory) / "census/credentials.json"
        document = _read_json(path, {"version": 1, "values": {}})
        if document.get("version") != 1 or not isinstance(document.get("values"), dict):
            raise ValueError("The private credentials file is malformed; it was preserved.")
        document["values"][name] = value
        document.update(revision=uuid.uuid4().hex, updated_utc=utc_now())
        _atomic_json(path, document)
    return {"name": name, "available": bool(value), "revision": document["revision"]}


class CensusControls:
    def __init__(self, repository, state_directory, defaults=None, logger=None, remote_reference="origin/main",
                 *, master_questions=False):
        self.master_questions = master_questions
        self.repository = Path(repository).expanduser().resolve()
        self.state_directory = Path(state_directory).expanduser().resolve()
        self.directory = self.state_directory / "census"
        self.logger = logger or (lambda *_args, **_kwargs: None)
        self.remote_reference = remote_reference
        self.defaults = dict(DEFAULT_SETTINGS)
        for name, value in (defaults or {}).items():
            if name in DEFAULT_SETTINGS:
                key, parsed = parse_setting(name, value)
                self.defaults[key] = parsed
        self.settings = dict(self.defaults)
        self.instructions, self.revision, self._credentials_revision = "", None, None
        self._answers, self._questions, self._errors, self._sources = {}, {}, [], {}
        self._mutex = threading.RLock()
        try:
            cached = _read_json(self.directory / "controls-cache.json", {})
        except (OSError, ValueError):
            cached = {}
        if not isinstance(cached, dict):
            cached = {}
        self._remote = cached.get("remote", {"settings": {}, "instructions": "", "answers": {}, "overrides_blob": None})
        self._local = cached.get("local", {"settings": {}, "answers": {}})
        for name in ("_remote", "_local"):
            saved = getattr(self, name)
            try:
                if not isinstance(saved, dict) or not isinstance(saved.get("settings", {}), dict) or not isinstance(saved.get("answers", {}), dict):
                    raise ValueError()
                saved["settings"] = dict(parse_setting(key, value) for key, value in saved.get("settings", {}).items())
                if not isinstance(saved.get("instructions", ""), str) or any(not isinstance(value, str) for value in saved.get("answers", {}).values()):
                    raise ValueError()
            except (TypeError, ValueError):
                setattr(self, name, {"settings": {}, "instructions": "", "answers": {}})
        self._last_report = None
        self._last_persisted_cache = None
        self._last_requested_summary = None
        self._owner_directions = cached.get("owner_directions", {})
        if not isinstance(self._owner_directions, dict) or not isinstance(self._owner_directions.get("fields", {}), dict):
            self._owner_directions = {}

    def _git(self, *args, check=True):
        environment = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
        if args and args[0] == "fetch":
            from substancenet_census_auth import census_git_authentication
            with census_git_authentication(self.repository, self.state_directory, environment=environment):
                result = subprocess.run(["git", "-C", str(self.repository), *args], capture_output=True, timeout=30, env=environment)
        else:
            result = subprocess.run(["git", "-C", str(self.repository), *args], capture_output=True, timeout=30, env=environment)
        if check and result.returncode:
            raise ValueError("Could not read the fetched owner controls; the last valid controls remain active.")
        return result

    def _file_at(self, name):
        listing = self._git("ls-tree", "-z", self.remote_reference, "--", name).stdout
        if not listing:
            return None, ""
        metadata = listing.split(b"\t", 1)[0].split()
        if len(metadata) != 3 or metadata[0] not in {b"100644", b"100755"} or metadata[1] != b"blob":
            raise ValueError(name + " must be an ordinary UTF-8 file.")
        return metadata[2].decode(), self._git("cat-file", "-p", metadata[2].decode()).stdout.decode("utf-8")

    def _load_credentials(self):
        path = self.directory / "credentials.json"
        if not path.exists():
            return []
        if path.stat().st_mode & 0o077:
            raise ValueError("Private credentials.json must have mode 600; run chmod 600 on that private file.")
        document = _read_json(path, {})
        if document.get("version") != 1 or not isinstance(document.get("values"), dict):
            raise ValueError("Private credentials.json is malformed; existing process credentials remain active.")
        if any(name not in SUPPORTED_CREDENTIALS or not isinstance(value, str) for name, value in document["values"].items()):
            raise ValueError("Private credentials.json contains an unsupported credential name or value type.")
        value = document["values"].get("OPENAI_API_KEY", "")
        if value.startswith(("ghp_", "github_pat_")):
            raise ValueError("OPENAI_API_KEY contains a GitHub token; replace it using the private credentials command.")
        changed = []
        if document.get("revision") != self._credentials_revision:
            for name, value in document["values"].items():
                if os.environ.get(name, "") != value:
                    changed.append(name)
                    if value:
                        os.environ[name] = value
                    else:
                        os.environ.pop(name, None)
            self._credentials_revision = document.get("revision")
        return changed

    def poll(self, fetch=False):
        with self._mutex, controls_lock(self.state_directory):
            errors, credentials_changed = [], []
            try:
                credentials_changed = self._load_credentials()
            except (OSError, ValueError) as error:
                errors.append(safe_text(error))
            try:
                if fetch:
                    self._git("fetch", "origin", "main")
                commit = self._git("rev-parse", self.remote_reference).stdout.decode().strip()
                overrides_blob, overrides = self._file_at("OVERRIDES.md")
                questions_blob, questions = self._file_at("QUESTIONS.md")
                self._remote = {**self._remote, "commit": commit}
                try:
                    settings, instructions = parse_overrides(overrides)
                    self._remote.update(settings=settings, instructions=instructions, overrides_blob=overrides_blob)
                except ValueError as error:
                    errors.append(safe_text(error))
                try:
                    answers = (_master_question_answers if self.master_questions else _question_answers)(questions)
                    self._remote.update(answers=answers, questions_blob=questions_blob,
                        max_question_number=max([44, *[int(value) for value in re.findall(r"^#{2,6}\s+Q-(\d{3,})\b", questions, re.M)]]))
                except ValueError as error:
                    errors.append(safe_text(error))
            except (OSError, ValueError, subprocess.TimeoutExpired, UnicodeError) as error:
                errors.append(safe_text(error))
            try:
                local = _read_json(self.directory / "owner-controls.json", {"version": 1, "settings": {}, "answers": {}})
                if local.get("version") != 1 or not isinstance(local.get("settings"), dict) or not isinstance(local.get("answers", {}), dict):
                    raise ValueError("Private owner-controls.json is malformed; prior valid local controls remain active.")
                parsed = dict(parse_setting(name, value) for name, value in local["settings"].items())
                instructions = local.get("instructions", "")
                if not isinstance(instructions, str) or any(not re.fullmatch(r"Q-\d{3,}", str(name)) or not isinstance(value, str) for name, value in local.get("answers", {}).items()):
                    raise ValueError("Private owner instructions or question answers are malformed.")
                _reject_credentials(instructions + "\n" + "\n".join(local.get("answers", {}).values()), "Private owner controls")
                prior_messages, answer_revs = local.get("earlier_instructions", []), local.get("answer_revisions", {})
                if (not isinstance(prior_messages, list) or not isinstance(answer_revs, dict)
                        or any(not isinstance(item, list) or len(item)!=2 or not isinstance(item[1], str) for item in prior_messages)
                        or any(q not in local.get("answers", {}) for q in answer_revs)
                        or any(not isinstance(k, str) or not re.fullmatch(r"[0-9a-f]{32}", k)
                               for k in [*(x[0] for x in prior_messages), *answer_revs.values(),
                                         *([local["instruction_revision"]] if "instruction_revision" in local else [])])):
                    raise ValueError("Private owner receipts are malformed; prior valid local controls remain active.")
                for _, prior in prior_messages:
                    _reject_credentials(prior, "Earlier local instructions")
                self._local = {**local, "settings": parsed}
            except (OSError, ValueError, TypeError) as error:
                errors.append(safe_text(error))
            self._owner_directions = update_owner_directions(self._owner_directions, self._remote.get("settings", {}),
                self._remote.get("answers", {}), self._local.get("answers", {}))
            assignment_errors = list(self._owner_directions.get("errors", {}).values())
            errors.extend(assignment_errors)
            directed = {name: record["value"] for name, record in self._owner_directions["fields"].items()}
            settings = {**self.defaults, **directed, **self._local.get("settings", {})}
            answers = {**self._remote.get("answers", {}), **self._local.get("answers", {})}
            answers = {name: value for name, value in answers.items() if value.strip()}
            instructions = self._remote.get("instructions", "")
            active_instructions = instructions
            earlier = self._local.get("earlier_instructions", []) if self.master_questions else []
            if earlier:
                instructions += "\n\nEarlier local instructions in this review, oldest first. Newer directions supersede conflicts.\n" + "\n\n".join(text for _, text in earlier)
            if self._local.get("instructions"):
                latest = "\n\nCurrent explicit local owner instructions (take precedence):\n" + self._local["instructions"]
                instructions += latest
                active_instructions += latest
            if answers:
                instructions += "\n\nCurrent owner answers:\n" + "\n\n".join(name + ": " + value for name, value in sorted(answers.items()))
            # Numeric settings apply deterministically. Prose and answers have
            # a distinct acknowledgement so reading text is never reported as
            # the agent having acted on it.
            self.planning_instructions = instructions.strip()
            identity = {"instructions": self.planning_instructions}
            if self.master_questions and ("instruction_revision" in self._local or self._local.get("answer_revisions")):
                identity.update(instruction_revision=self._local.get("instruction_revision"),
                                answer_revisions=self._local.get("answer_revisions", {}))
            self.planning_revision = _digest(identity)
            if assignment_errors:
                instructions += "\n\nRuntime setting assignments needing correction (not applied):\n" + "\n".join(assignment_errors)
            instructions += "\n\nEffective runtime settings (newer explicit owner directions supersede historical answer assignments):\n" + json.dumps(settings, sort_keys=True)
            revision = _digest({"settings": settings, "instructions": instructions,
                                "overrides_blob": self._remote.get("overrides_blob"),
                                "local_revision": self._local.get("revision"), "credential_revision": self._credentials_revision})
            changed = revision != self.revision
            answered = [name for name, value in answers.items() if self._answers.get(name) != value]
            self.settings, self.instructions, self.revision, self._answers = settings, instructions.strip(), revision, answers
            self._errors = errors
            self._sources = {"remote_commit": self._remote.get("commit"), "remote_overrides_blob": self._remote.get("overrides_blob"),
                             "local_revision": self._local.get("revision"), "local_fields": sorted(self._local.get("settings", {})),
                             "owner_setting_sources": {name: {key: value for key, value in record.items() if key != "value"}
                                                       for name, record in self._owner_directions["fields"].items()},
                             "precedence": "Explicit local setting fields remain pinned until cleared. Otherwise the latest observed explicit change to each setting wins; historical answers are not replayed."}
            try:
                questions_document = _read_json(self.directory / "questions.json", {"version": 1, "questions": {}})
                questions = questions_document.get("questions")
                if (questions_document.get("version") != 1 or not isinstance(questions, dict)
                        or any(not isinstance(q, dict) or not re.fullmatch(r"Q-\d{3,}", str(q.get("id", ""))) for q in questions.values())):
                    raise ValueError("Private questions.json is malformed; existing questions remain active.")
                self._questions = questions
            except (OSError, ValueError, TypeError) as error:
                errors.append(safe_text(error))
            questions_changed = False
            for question in self._questions.values():
                question["answer"] = answers.get(question["id"], "")
                if (question.get("resolution") and question.get("resolved_answer_digest") is not None
                        and question["resolved_answer_digest"] != _digest(question["answer"])):
                    question.update(resolution="", reopened_utc=utc_now())
                    questions_changed = True
            if questions_changed:
                _atomic_json(self.directory / "questions.json", {"version": 1, "questions": self._questions})
            cache = {"version": 1, "remote": self._remote, "local": self._local, "owner_directions": self._owner_directions}
            cache_digest = _digest(cache)
            if cache_digest != self._last_persisted_cache:
                _atomic_json(self.directory / "controls-cache.json", cache)
                self._last_persisted_cache = cache_digest
            requested_summary = self.summary()
            requested_digest = _digest(requested_summary)
            if requested_digest != self._last_requested_summary:
                _atomic_json(self.directory / "controls-requested.json", requested_summary)
                self._last_requested_summary = requested_digest
            result = {"changed": changed, "settings": dict(settings), "instructions": self.instructions,
                      "revision": revision, "sources": dict(self._sources), "errors": list(errors),
                      "answered_questions": answered, "credentials_changed": credentials_changed,
                      "planning_instructions": self.planning_instructions, "planning_revision": self.planning_revision}
            if self.master_questions:
                # Keep earlier prose visible to the supervisor without replaying
                # a superseded command as an explicit owner release.
                result["active_instructions"] = active_instructions
                messages = [*earlier, (self._local.get("instruction_revision"), self._local.get("instructions", ""))]
                result["local_receipts"] = [(key, "instruction", text) for key, text in messages if key]
                result["local_receipts"].extend((key, "answer " + q, "") for q, key in self._local.get("answer_revisions", {}).items())
            report_key = (revision, tuple(errors))
            if report_key != self._last_report:
                self.logger("census_owner_controls", message="Owner controls read; " + ("invalid edits need attention." if errors else "awaiting application acknowledgement."),
                            revision=revision, settings=settings, sources=self._sources, errors=errors)
                self._last_report = report_key
            return result

    @property
    def requested_action(self):
        return self.settings.get("action", "run")

    @property
    def has_pending_questions(self):
        return any(not question.get("resolution") and not self._answers.get(question["id"]) for question in self._questions.values())

    def summary(self):
        applied = _read_json(self.directory / "controls-applied.json", {})
        review = _read_json(self.directory / "instructions-applied.json", {})
        planning_revision = getattr(self, "planning_revision", None)
        has_instructions = bool(getattr(self, "planning_instructions", ""))
        return {"revision": self.revision, "settings": dict(self.settings), "sources": dict(self._sources),
                "errors": list(self._errors), "applied_revision": applied.get("revision"),
                "applied_utc": applied.get("applied_utc"), "pending_application": self.revision != applied.get("revision"),
                "instructions_revision": planning_revision,
                "instructions_applied_revision": review.get("revision"),
                "instructions_state": (review.get("state", "pending_review") if review.get("revision") == planning_revision
                                       else "pending_review" if has_instructions else "none"),
                "instructions_outcome": review.get("message") if review.get("revision") == planning_revision else None,
                "pending_questions": [q["id"] for q in self._questions.values() if not q.get("resolution") and not self._answers.get(q["id"])],
                "credential_names_available": sorted(name for name in SUPPORTED_CREDENTIALS if os.environ.get(name))}

    def acknowledge_instruction_review(self, revision, state, message, worker_revision=None):
        """Record an actual agent outcome separately from applied numeric settings."""
        with self._mutex, controls_lock(self.state_directory):
            if not revision or revision != getattr(self, "planning_revision", None):
                return False
            if self.master_questions and _read_json(self.directory / "owner-controls.json", {}).get("revision") != self._local.get("revision"):
                return False
            _atomic_json(self.directory / "instructions-applied.json", {
                "version": 1, "revision": revision, "state": state, "message": safe_text(message),
                "instruction_revision": self._local.get("instruction_revision"),
                "worker_revision": worker_revision, "updated_utc": utc_now()})
        return True

    def acknowledge_applied(self, revision=None, settings=None):
        revision = revision or self.revision
        if revision != self.revision:
            raise ValueError("Cannot acknowledge a superseded owner-control revision.")
        with self._mutex, controls_lock(self.state_directory):
            _atomic_json(self.directory / "controls-applied.json", {"version": 1, "revision": revision,
                         "applied_utc": utc_now(), "settings": settings or self.settings})
            path = self.directory / "questions.json"
            document = _read_json(path, {"version": 1, "questions": {}})
            changed = False
            for question in document.get("questions", {}).values():
                answer = self._answers.get(question["id"], "")
                digest = _digest(answer)
                if answer and question.get("acknowledged_answer_digest") != digest:
                    question.update(acknowledged_answer_digest=digest, acknowledged_revision=revision,
                                    acknowledged_utc=utc_now())
                    changed = True
            if changed:
                _atomic_json(path, document)
                self._questions = document["questions"]
        self.logger("census_owner_controls_applied", message="Owner controls applied to the running census.", revision=revision, settings=settings or self.settings)

    def question(self, key, title, detail, options=None):
        key = str(key)
        with self._mutex, controls_lock(self.state_directory):
            path = self.directory / "questions.json"
            document = _read_json(path, {"version": 1, "questions": {}})
            questions = document["questions"]
            if key not in questions:
                maximum = max([44, int(self._remote.get("max_question_number", 44)),
                               *[int(value["id"].split("-")[1]) for value in questions.values()]])
                questions[key] = {"id": f"Q-{maximum + 1:03d}", "key": key, "created_utc": utc_now()}
            question = questions[key]
            question.update(title=safe_text(title).replace("\n", " "), detail=safe_text(detail),
                            options=[safe_text(value) for value in (options or [])], updated_utc=utc_now())
            question.setdefault("resolution", "")
            _atomic_json(path, document)
            self._questions = questions
            return question["id"]

    publish_question = question

    def resolve_question(self, key, resolution, *, expected_answer=None):
        with self._mutex, controls_lock(self.state_directory):
            if expected_answer is not None and self._answers.get(key, "") != expected_answer:
                raise ValueError("The owner answer changed. Review it before recording application.")
            path = self.directory / "questions.json"
            document = _read_json(path, {"version": 1, "questions": {}})
            target = next((q for k, q in document["questions"].items() if k == key or q["id"] == key), None)
            if target:
                target.update(resolution=safe_text(resolution), resolved_utc=utc_now(),
                              resolved_answer_digest=_digest(self._answers.get(target["id"], "")))
                _atomic_json(path, document)
                self._questions = document["questions"]

    def render_questions(self, existing_text, *, updated_identifier=None, resolution=None, include_new=True):
        """Preserve the owner's master queue during both publication and Git conflict recovery."""
        if not self.master_questions:
            return self._question_proposal(existing_text)
        from substancenet_master_reporting import (
            _question_block, _question_lines, _question_sections, merge_question_sections,
        )
        _reject_credentials(existing_text, "QUESTIONS.md")
        with self._mutex:
            text = existing_text
            if include_new or updated_identifier is not None:
                # Never copy a private answer into a new public section. The
                # checked-in document is authoritative for public wording.
                proposal = self._question_proposal("", public=True)
                text = merge_question_sections(text, proposal, updated_identifier, resolution)
            bounds = _question_block(text)
            if not bounds:
                return text
            block = text[slice(*bounds)]
            records = {q["id"]: q for q in self._questions.values()}
            local = self._local.get("answers", {})
            for identifier, start, end in reversed(_question_sections(block)):
                if identifier == updated_identifier:
                    continue
                section = block[start:end]
                public = _master_question_answers(section).get(identifier, "")
                answer = local.get(identifier, public).strip()
                record = records.get(identifier, {})
                for offset, line in _question_lines(section):
                    if re.match(r"^\s*(?:\*\*)?(?:Owner answer|Answer|Decision)(?:\*\*)?\s*:", line, re.I):
                        break
                    field = re.match(r"^[ \t]{0,3}\*\*Status:\*\*[ \t]*([^\r\n]*?)\s*$", line, re.I)
                    if not field:
                        continue
                    old = field[1].casefold()
                    if old == "resolved":
                        # Only the control reader can reopen a recorded decision.
                        if not record.get("reopened_utc") or record.get("resolution"):
                            break
                    elif old not in {"awaiting owner", "answered; awaiting application",
                                     "answered; acknowledged", "answered; correction needed"}:
                        break
                    if not answer:
                        status = "awaiting owner"
                    elif any(identifier in error for error in self._errors):
                        status = "answered; correction needed"
                    elif record.get("acknowledged_answer_digest") == _digest(answer):
                        status = "answered; acknowledged"
                    else:
                        status = "answered; awaiting application"
                    at = start + offset
                    block = block[:at + field.start(1)] + status + block[at + field.end(1):]
                    break
            return text[:bounds[0]] + block + text[bounds[1]:]

    def _question_proposal(self, existing_text, *, public=False):
        """Replace only the managed section; preserve owner answers and old rulings."""
        _reject_credentials(existing_text, "QUESTIONS.md")
        existing_answers = _question_answers(existing_text)
        answer_values = {**existing_answers, **self._answers}
        questions = sorted(self._questions.values(), key=lambda q: q["id"])
        preserved_sections = []
        if QUESTION_START in existing_text and QUESTION_END in existing_text:
            managed = existing_text.split(QUESTION_START, 1)[1].split(QUESTION_END, 1)[0]
            known_ids = {question["id"] for question in questions}
            for section in re.split(r"(?=^#{2,6}\s+Q-\d{3,}\b)", managed, flags=re.M):
                heading = re.match(r"^#{2,6}\s+(Q-\d{3,})\b", section)
                if heading and heading.group(1) not in known_ids:
                    preserved_sections.append(section.rstrip())
        lines = [QUESTION_START, "## Live census questions", "",
                 "Edit **Answer:** below and commit to GitHub, or use the local `answer` command. The running agent acknowledges new answers in status.", ""]
        unresolved = sum(not _question_answers(section) and not re.search(r"\*\*Status:\*\*\s*resolved\b", section, re.I)
                         for section in preserved_sections)
        for question in questions:
            answer = answer_values.get(question["id"], "")
            acknowledged = answer and question.get("acknowledged_answer_digest") == _digest(answer)
            status = ("resolved" if question.get("resolution") else "answered; correction needed" if answer and any(question["id"] in error for error in self._errors)
                      else "answered; acknowledged" if acknowledged else "answered; awaiting application" if answer else "awaiting owner")
            unresolved += not question.get("resolution") and not answer
            lines.extend([f"### {question['id']} — {question['title']}", "", "**Status:** " + status, "", question["detail"], ""])
            if question.get("options"):
                lines.extend(["Suggested answers:", "", *["- " + value for value in question["options"]], ""])
            lines.extend(["**Answer:** " + ("" if public else answer), ""])
            if question.get("resolution"):
                lines.extend(["**Resolution:** " + question["resolution"], ""])
        if not questions:
            lines.extend(["No current questions. Technical work continues without asking again about settled permissions.", ""])
        for section in preserved_sections:
            lines.extend([section, ""])
        lines.append(QUESTION_END)
        block = "\n".join(lines)
        if QUESTION_START in existing_text and QUESTION_END in existing_text:
            before, remainder = existing_text.split(QUESTION_START, 1)
            _, after = remainder.split(QUESTION_END, 1)
            rendered = before + block + after
        else:
            rendered = existing_text.rstrip() + "\n\n" + block + "\n"
        summary = "**No open questions.**" if not unresolved else f"**{unresolved} open question{'s' if unresolved != 1 else ''}.** See Live census questions below."
        rendered = re.sub(r"\*\*(?:No|\d+) open questions?\.\*\*(?: See Live census questions below\.)?", summary, rendered, count=1)
        next_number = max([44, int(self._remote.get("max_question_number", 44)), *[int(q["id"].split("-")[1]) for q in questions]]) + 1
        rendered = re.sub(r"(next new question number is \*\*)Q-\d+(\*\*)", lambda match: match.group(1) + f"Q-{next_number:03d}" + match.group(2), rendered, flags=re.I)
        return rendered
