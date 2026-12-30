"""Owner controls for the existing Parquet master spending epoch.

Private master requests override the current Markdown table, which overrides
the compatibility defaults. This module never reads census/cleanup controls,
opens a spending ledger, starts work, or publishes to GitHub.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import tempfile
import uuid


BUDGET_EPOCH = "parquet-master-v1"
CONTROL_FIELDS = (
    "action", "budget_usd", "project_budget_usd", "max_workers",
    "requested_workers", "shell_seconds", "github_seconds", "max_model_calls",
)
DEFAULT_CONTROLS = {
    "version": 1, "budget_epoch": BUDGET_EPOCH, "action": "run",
    "budget_usd": 30.0, "project_budget_usd": 200.0, "max_workers": 8,
    "requested_workers": None, "shell_seconds": 30.0, "github_seconds": 300.0,
    "max_model_calls": None,
}
_ALIASES = {
    "run_budget_usd": "budget_usd", "run_budget": "budget_usd",
    "run_spending_usd": "budget_usd", "project_budget": "project_budget_usd",
    "project_spending_usd": "project_budget_usd", "worker_ceiling": "max_workers",
    "workers": "requested_workers", "repair_model_calls": "max_model_calls",
    "repair_packets": "max_repair_packets", "repair_attempt_minutes": "repair_minutes",
    "diagnostic_interval_seconds": "worker_stall_seconds",
    "control_poll_seconds": "controls_seconds",
}
# These continue through the installed runtime parser; they are not master
# spending/action requests and must not become private master overrides.
_OTHER_RUNTIME_FIELDS = {
    "max_repair_packets", "repair_minutes", "worker_stall_seconds", "controls_seconds",
    "reserve_gb", "profile_read_gib", "metadata_max_mib", "sample_rows", "sample_bytes",
    "probe_read_mib", "probe_minutes", "max_probes", "reasoning_effort",
    "repair_shell_seconds", "repair_request_seconds", "repair_max_input_bytes",
    "repair_max_output_tokens",
}


def _digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _field_name(name):
    if not isinstance(name, str):
        raise ValueError("Master control names must be text.")
    normalized = re.sub(r"[\s-]+", "_", name.strip().strip("`").casefold())
    return _ALIASES.get(normalized, normalized)


def _parse_value(name, value):
    if isinstance(value, str):
        value = value.strip().strip("`")
    if name == "action":
        action = str(value).casefold()
        action = "run" if action == "resume" else action
        if action not in {"run", "pause", "stop"}:
            raise ValueError("action must be run, pause, or stop.")
        return action
    if name == "requested_workers":
        if value is None or isinstance(value, str) and value.casefold() == "auto":
            return None
        if isinstance(value, bool) or not re.fullmatch(r"[1-9][0-9]*", str(value)):
            raise ValueError("requested_workers must be a positive integer or auto.")
        return int(value)
    if name == "max_model_calls" and (value is None or isinstance(value, str)
            and value.casefold() in {"none", "unlimited", "no limit"}):
        return None
    try:
        if isinstance(value, bool):
            raise ValueError()
        number = float(value)
        if not math.isfinite(number) or number < 0 or name != "max_model_calls" and number == 0:
            raise ValueError()
        if name in {"max_workers", "max_model_calls"}:
            if not number.is_integer():
                raise ValueError()
            return int(number)
        return number
    except (TypeError, ValueError, OverflowError):
        qualifier = "a nonnegative integer or none" if name == "max_model_calls" else (
            "a positive integer" if name == "max_workers" else "a positive finite number")
        raise ValueError(name + " must be " + qualifier + ".") from None


def _parse_fields(values, *, ignore_other=False):
    if not isinstance(values, dict):
        raise ValueError("Master settings must be an object.")
    parsed = {}
    for raw_name, value in values.items():
        name = _field_name(raw_name)
        if ignore_other and name in _OTHER_RUNTIME_FIELDS:
            continue
        if name not in CONTROL_FIELDS:
            raise ValueError("Unknown master control: " + name)
        if name in parsed:
            raise ValueError("Master controls repeat setting " + name + ".")
        parsed[name] = _parse_value(name, value)
    return parsed


def _check_identity(document):
    if not isinstance(document, dict) or type(document.get("version")) is not int or document["version"] != 1:
        raise ValueError("Master controls require version 1.")
    if document.get("budget_epoch") != BUDGET_EPOCH:
        raise ValueError("Master controls must retain the parquet-master-v1 spending epoch.")


def _check_workers(settings):
    requested, ceiling = settings.get("requested_workers"), settings.get("max_workers")
    if requested is not None and ceiling is not None and requested > ceiling:
        raise ValueError("requested_workers exceeds max_workers.")


def parse_markdown_controls(markdown):
    """Read recognized owner settings from the existing Supervisor Settings table.

The installed parser remains responsible for unrelated runtime controls and
prose. Historical settings in Instructions are never interpreted here.
"""
    if not isinstance(markdown, str):
        raise ValueError("OVERRIDES.md must be text.")
    settings, section, seen_sections, seen_fields = {}, None, set(), set()
    for raw in markdown.splitlines():
        stripped = raw.strip()
        if stripped.casefold() in {"## supervisor settings", "## instructions"}:
            section = stripped.casefold()
            if section in seen_sections:
                raise ValueError("OVERRIDES.md repeats " + stripped + ".")
            seen_sections.add(section)
            continue
        if section != "## supervisor settings" or not stripped:
            continue
        if not stripped.startswith("|") or not stripped.endswith("|"):
            raise ValueError("Use a two-column Setting/Value table under Supervisor Settings.")
        cells = [cell.strip().strip("`") for cell in stripped[1:-1].split("|")]
        if len(cells) != 2:
            raise ValueError("Each Supervisor Settings row requires two columns.")
        if ([cell.casefold() for cell in cells] == ["setting", "value"]
                or all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)):
            continue
        if cells[0].casefold() == "acknowledged credential incidents":
            continue
        name = _field_name(cells[0])
        if name in seen_fields:
            raise ValueError("OVERRIDES.md repeats setting " + name + ".")
        seen_fields.add(name)
        if name in _OTHER_RUNTIME_FIELDS:
            continue
        if name not in CONTROL_FIELDS:
            raise ValueError("Unknown master control: " + name)
        settings[name] = _parse_value(name, cells[1])
    return settings


def _directory(state_directory):
    state_directory = Path(state_directory).expanduser()
    directory = state_directory / "parquet-master"
    for path in (state_directory, directory):
        if path.is_symlink() or path.exists() and not path.is_dir():
            raise ValueError("Master owner controls require ordinary private directories.")
    return directory


def _empty_document():
    return {"version": 1, "budget_epoch": BUDGET_EPOCH, "settings": {},
            "field_revisions": {}, "revision": None, "updated_utc": None}


def read_local_controls(state_directory):
    """Read private master requests without creating files or consulting old stages."""
    path = _directory(state_directory) / "owner-controls.json"
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return _empty_document()
    except OSError as error:
        raise ValueError("Could not read the private master owner controls.") from error
    with os.fdopen(descriptor, "r", encoding="utf-8") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Master owner controls must be an ordinary file.")
        document = json.load(stream)
    _check_identity(document)
    settings = _parse_fields(document.get("settings"))
    _check_workers(settings)
    field_revisions = document.get("field_revisions", {})
    if (not isinstance(field_revisions, dict) or set(field_revisions) - set(settings)
            or any(not isinstance(value, str) or not value for value in field_revisions.values())):
        raise ValueError("Master owner control field revisions are malformed.")
    # A stage-specific document without request tokens remains readable. Its
    # fields get stable content identities until the owner next updates them.
    field_revisions = {name: field_revisions.get(name) or "content-" + _digest({name: value})
                       for name, value in settings.items()}
    result = {"version": 1, "budget_epoch": BUDGET_EPOCH, "settings": settings,
              "field_revisions": field_revisions, "updated_utc": document.get("updated_utc")}
    result["revision"] = _digest({key: result[key] for key in (
        "version", "budget_epoch", "settings", "field_revisions")})
    return result


def _base_controls(defaults, remote_settings):
    controls = dict(DEFAULT_CONTROLS)
    if defaults is not None:
        _check_identity(defaults)
        controls.update(_parse_fields({name: value for name, value in defaults.items()
            if name not in {"version", "budget_epoch"}}, ignore_other=True))
    remote = _parse_fields(remote_settings if remote_settings is not None else {}, ignore_other=True)
    controls.update(remote)
    return controls, remote


def resolve_controls(defaults, remote_settings, state_directory):
    """Resolve explicit private requests, current Markdown, and master defaults."""
    controls, remote = _base_controls(defaults, remote_settings)
    local = read_local_controls(state_directory)
    controls.update(local["settings"])
    _check_workers(controls)
    sources, field_revisions = {}, {}
    for name in CONTROL_FIELDS:
        if name in local["settings"]:
            sources[name] = "local"
            field_revisions[name] = "local:" + local["field_revisions"][name]
        else:
            sources[name] = "github" if name in remote else "compatibility"
            field_revisions[name] = sources[name] + ":" + _digest({name: controls[name]})
    result = {"controls": controls, "sources": sources, "field_revisions": field_revisions,
              "local_revision": local["revision"], "local_fields": sorted(local["settings"])}
    result["revision"] = _digest({name: result[name] for name in (
        "controls", "sources", "field_revisions")})
    return result


@contextmanager
def _owner_control_lock(state_directory):
    directory = _directory(state_directory)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = directory / "owner-controls.lock"
    descriptor = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Master owner control lock must be an ordinary file.")
        fcntl.flock(stream, fcntl.LOCK_EX)
        try:
            yield directory
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def _write_document(directory, document):
    descriptor, temporary = tempfile.mkstemp(prefix=".owner-controls-", dir=directory)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(document, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, directory / "owner-controls.json")
        directory_descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory_descriptor)
        finally:
            os.close(directory_descriptor)
    finally:
        Path(temporary).unlink(missing_ok=True)


def update_local_controls(state_directory, updates=None, *, clear_fields=(),
                          defaults=None, remote_settings=None):
    """Atomically update only named master fields; preserve other owner requests.

Each explicitly supplied field receives a new request token, including a
repeated value. Unrelated controls retain their tokens. This lets the supervisor
distinguish a new budget direction from a pause or worker-count change.
"""
    updates = _parse_fields(updates if updates is not None else {})
    if isinstance(clear_fields, str):
        clear_fields = (clear_fields,)
    clear_fields = {_field_name(name) for name in clear_fields}
    if clear_fields - set(CONTROL_FIELDS):
        raise ValueError("Unknown master controls to clear: " + ", ".join(sorted(clear_fields - set(CONTROL_FIELDS))))
    if not updates and not clear_fields:
        return read_local_controls(state_directory)
    with _owner_control_lock(state_directory) as directory:
        previous = read_local_controls(state_directory)
        settings = {name: value for name, value in previous["settings"].items() if name not in clear_fields}
        field_revisions = {name: token for name, token in previous["field_revisions"].items()
                           if name not in clear_fields}
        settings.update(updates)
        field_revisions.update({name: uuid.uuid4().hex for name in updates})
        if defaults is not None or remote_settings is not None:
            effective, _ = _base_controls(defaults, remote_settings)
            _check_workers({**effective, **settings})
        else:
            _check_workers(settings)
        if settings == previous["settings"] and field_revisions == previous["field_revisions"]:
            return previous
        document = {"version": 1, "budget_epoch": BUDGET_EPOCH, "settings": settings,
                    "field_revisions": field_revisions,
                    "updated_utc": datetime.now(timezone.utc).isoformat()}
        document["revision"] = _digest({key: document[key] for key in (
            "version", "budget_epoch", "settings", "field_revisions")})
        _write_document(directory, document)
        return document
