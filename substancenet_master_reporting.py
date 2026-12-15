"""Human-readable reports derived from saved master checkpoints.

Canonical tables, batch attempts, private pilots and physical files have different
scopes. Reports do not infer final-product completion from any one of those counts.
Static Markdown uses absolute observation times; only the terminal shows age at read.
"""
from datetime import datetime, timezone
import math
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


STAGE_NAMES = {
    1: "Freeze and index inputs",
    2: "Implement readers",
    3: "Convert native tables",
    4: "Account for tables and provenance",
    5: "Assemble master and source documents",
    6: "Verify master access",
}
STATUS_START = "<!-- substancenet-master:start -->"
STATUS_END = "<!-- substancenet-master:end -->"
FINAL_PRODUCT = (
    "Source-native Parquet, a sibling source-document map linking native records and fields "
    "to their retained inputs, and a read-only access interface. Original-file packaging "
    "and public upload readiness are tracked separately."
)
RECONCILED_STATES = {
    "reconciled", "passed", "passed_with_limitations", "complete", "complete_with_limitations"
}


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _items(value):
    return value if isinstance(value, (list, tuple)) else []


def _source_label(text, names):
    match = re.search(r"row-(\d+)(?:-[a-z-]+)?", str(text))
    name = names.get(str(int(match.group(1)))) if match else None
    return str(text).replace(match.group(0), name + " (" + match.group(0) + ")", 1) if name and name not in str(text) else str(text)


def _count(value):
    return value if type(value) is int and value >= 0 else None


def _number(value):
    return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None


def _display(value):
    value = _count(value)
    return f"{value:,}" if value is not None else "unknown"


def _money(value):
    value = _number(value)
    return f"${value:,.2f}" if value is not None else "unknown"


def _fraction(numerator, denominator):
    text = f"{_display(numerator)} / {_display(denominator)}"
    if numerator is not None and denominator and numerator <= denominator:
        text += f" ({100 * numerator / denominator:.1f}%)"
    return text


def _age(seconds):
    seconds = int(max(0, seconds))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60}s"
    if seconds < 86400:
        return f"{seconds // 3600}h {(seconds % 3600) // 60}m"
    return f"{seconds // 86400}d {(seconds % 86400) // 3600}h"


def _datetime(value):
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return stamp if stamp.tzinfo is not None else stamp.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _timestamp(value):
    stamp = _datetime(value)
    if stamp is None:
        return "unknown"
    try:
        local = stamp.astimezone(ZoneInfo("America/Chicago"))
    except ZoneInfoNotFoundError:
        local = stamp.astimezone(timezone.utc)
    return f"{local:%Y-%m-%d %H:%M:%S %Z} ({stamp.astimezone(timezone.utc):%Y-%m-%d %H:%M:%S UTC})"


def _checkpoint_age(record, now):
    stamp = _datetime(record.get("updated_utc"))
    if stamp is None:
        return "Checkpoint time unknown; live state unverified"
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    elapsed = (current - stamp).total_seconds()
    if elapsed < -60:
        return "Checkpoint timestamp is ahead of this clock; live state unverified"
    interval = _number(_mapping(record.get("settings")).get("github_seconds")) or 300
    text = f"Age at this read: {_age(elapsed)}"
    if elapsed > max(120, 2 * interval):
        text += "; stale checkpoint, live state unverified"
    return text


def _safe_link(value):
    """Use only repository-relative evidence links in public reports."""
    if not isinstance(value, str) or not value or value.startswith(("/", "~")):
        return None
    if re.search(r"[\s():<>?\\]", value) or ".." in value.split("/"):
        return None
    return value


def _evidence_links(values):
    links = []
    for value in _items(values):
        path = _safe_link(value)
        if path and path not in links:
            links.append(path)
    return " · ".join(f"[{path}]({path})" for path in links)


def _budget_summary(record):
    settings = _mapping(record.get("settings"))
    spending = _mapping(record.get("spending"))
    available = {}
    for prefix, setting in (("run", "budget_usd"), ("project", "project_budget_usd")):
        values = [_number(settings.get(setting)), _number(spending.get(prefix + "_usd")),
                  _number(spending.get(prefix + "_reserved_usd"))]
        available[prefix] = max(0, values[0] - values[1] - values[2]) if all(value is not None for value in values) else None
    reported_remaining = _number(spending.get("remaining_usd"))
    limits = [value for value in available.values() if value is not None]
    if reported_remaining is not None:
        limits.append(reported_remaining)
    spendable = min(limits) if len(limits) >= 2 or reported_remaining is not None else None
    summary = (
        f"Run {_money(spending.get('run_usd'))} / {_money(settings.get('budget_usd'))}; "
        f"{_money(spendable)} available this run; reserved {_money(spending.get('run_reserved_usd'))}. "
        f"Project {_money(spending.get('project_usd'))} / {_money(settings.get('project_budget_usd'))}; "
        f"{_money(available['project'])} remaining after reservations; reserved {_money(spending.get('project_reserved_usd'))}"
    )
    return summary


def _estimate_summary(record, inventory_reconciled):
    estimate = _mapping(record.get("progress_estimate"))
    lower, upper = (_number(estimate.get(key)) for key in ("lower_percent", "upper_percent"))
    evidence = _evidence_links(estimate.get("evidence_paths"))
    basis = str(estimate.get("basis") or "").strip()
    valid = (estimate.get("scope") == "final_product" and lower is not None and upper is not None
             and lower <= upper <= 100 and basis and evidence)
    if valid:
        percent = f"{lower:g}%" if lower == upper else f"{lower:g}–{upper:g}%"
        return {"value": percent + " estimated", "basis": basis, "evidence": evidence,
                "assumptions": [str(value) for value in _items(estimate.get("assumptions")) if value],
                "missing": [], "updated": _timestamp(estimate.get("updated_utc")), "available": True}
    missing = []
    if not inventory_reconciled:
        missing.append("canonical table coverage and identity-preserving associations for retained batch/pilot outputs")
    missing += ["remaining reader and provenance work", "read-only access demonstration", "linked package readiness"]
    return {"value": "Not yet defensibly estimated", "basis": str(estimate.get("unavailable_reason") or
                "The recorded batch totals do not establish the completed share of the final product."),
            "evidence": evidence, "assumptions": [], "missing": missing,
            "updated": "unknown", "available": False}


def _file_coverage_summary(record):
    coverage = _mapping(record.get("file_coverage"))
    files = _mapping(coverage.get("files"))
    counts = {name: _count(files.get(name)) for name in ("total", "completed", "partial", "pending", "blocked", "non_data_references")}
    valid = (coverage.get("scope") == "frozen_census_file_processing"
             and coverage.get("state") in {"measured", "stale"}
             and all(value is not None for value in counts.values())
             and sum(counts[name] for name in ("completed", "partial", "pending", "blocked")) == counts["total"])
    if not valid:
        return {"available": False, "value": "Existing census file estimate not recorded",
                "detail": str(coverage.get("issue") or "The next runtime refresh derives this estimate from the existing census and retained output receipts."),
                "updated": "unknown", "rows": [], "basis": "", "limitations": [], "issue": ""}
    if counts["total"]:
        percentage = 100 * counts["completed"] / counts["total"]
        if counts["completed"] < counts["total"]:
            percentage = min(99.9, percentage)
        value = f"~{percentage:.1f}% files complete ({counts['completed']:,} / {counts['total']:,} data files)"
    else:
        value = "No data files in denominator; only reference records are indexed"
    if coverage.get("state") == "stale":
        value = "Last measured " + value
    detail = "; ".join(f"{counts[name]:,} {name}" for name in ("completed", "partial", "pending", "blocked"))
    detail += f"; {counts['non_data_references']:,} non-data references outside the data denominator"
    rows = [(label, _display(files.get(key))) for key, label in (
        ("total", "Data files in denominator"), ("completed", "Completed files"),
        ("partial", "Partially completed files"), ("pending", "Pending files"),
        ("blocked", "Blocked files"), ("non_data_references", "Non-data references, outside denominator"),
        ("without_table_entries", "Data files without native table entries"),
        ("missing_reader_or_table_mapping", "Files needing a reader or table mapping"),
    )]
    return {"available": True, "value": value, "detail": detail, "rows": rows,
            "updated": _timestamp(coverage.get("as_of")),
            "basis": str(coverage.get("basis") or "Exact census table IDs connect retained output receipts to census asset IDs.") + " " + str(coverage.get("denominator") or ""),
            "limitations": [str(value) for value in _items(coverage.get("limitations"))],
            "issue": str(coverage.get("issue") or "")}


def _delivery_component(record, identifier, fallback):
    verified = _mapping(record.get("master_product_verification"))
    if (verified.get("scope") == "private_master_parquet_and_source_documents"
            and verified.get("state") in {"master_ready", "complete"}):
        if identifier == "linked_package":
            return "Master Parquet and sibling source-document companion verified"
        if identifier == "access_interface":
            roots = _count(verified.get("native_trace_roots_demonstrated"))
            return (f"Native record/field source tracing demonstrated across {_display(roots)} retained output roots"
                    if roots is not None else "Native record/field source tracing verified")
    companion = _mapping(record.get("source_document_map"))
    if identifier == "linked_package" and companion.get("state") in {"prepared", "partial"}:
        counts = _mapping(companion.get("counts"))
        return (f"Source-document companion {companion['state']}: {_display(counts.get('tables'))} tables, "
                f"{_display(counts.get('documents'))} source documents, {_display(counts.get('unresolved_tables'))} unresolved links; "
                "whole-master verification remains open")
    milestones = record.get("milestones")
    item = (_mapping(milestones.get(identifier)) if isinstance(milestones, dict) else
            next((_mapping(value) for value in _items(milestones) if _mapping(value).get("id") == identifier), {}))
    return ": ".join(str(item[key]) for key in ("state", "detail") if item.get(key)) or fallback


def _advancement_summary(record):
    advancement = _mapping(record.get("advancement"))
    since, until = (_datetime(advancement.get(key)) for key in ("since_utc", "until_utc"))
    evidence = _evidence_links(advancement.get("evidence_paths"))
    valid_interval = since is not None and until is not None and since <= until
    resolved = _count(advancement.get("original_tasks_resolved"))
    adopted = _count(advancement.get("outputs_adopted"))
    milestones = [str(item) for item in _items(advancement.get("milestones_completed")) if item]
    intermediate = [str(item) for item in _items(advancement.get("intermediate_progress")) if item]
    if not valid_interval:
        return {"text": "No measured advancement interval was retained in this checkpoint.",
                "interval": "Not recorded", "details": [], "evidence": evidence,
                "note": "Original task resolutions, adopted outputs and completed milestones need a prior checkpoint; batch attempts and heartbeats are not a substitute."}
    facts = []
    if resolved is not None:
        facts.append(f"{resolved:,} original tasks resolved")
    if adopted is not None:
        facts.append(f"{adopted:,} existing outputs adopted")
    if milestones:
        facts.append(f"{len(milestones):,} deliverable milestones completed")
    if intermediate:
        facts.append(f"{len(intermediate):,} recorded intermediate updates")
    return {"text": "; ".join(facts) if facts else "No original-task or milestone advancement was recorded for this interval.",
            "interval": _timestamp(advancement.get("since_utc")) + " to " + _timestamp(advancement.get("until_utc")),
            "details": milestones + intermediate, "evidence": evidence,
            "note": "Advancement counts refer to canonical task outcomes and retained receipts; retries and private pilots do not add unique coverage."}


def _original_outcome_summary(record):
    counts = _mapping(record.get("original_task_counts"))
    if not counts:
        return {"text": "No original-task measurement was retained in this checkpoint.",
                "updated": "unknown", "scope": "Batch totals do not establish canonical original-task outcomes."}
    text = (f"{_display(counts.get('physically_complete_original_tables'))} physically complete / "
            f"{_display(counts.get('known_original_tables'))} known original task IDs; "
            f"{_display(counts.get('adopted_original_tables'))} adopted outputs included in the completed count. "
            f"{_display(counts.get('failed_original_tables'))} failed, "
            f"{_display(counts.get('held_original_tables'))} held, "
            f"{_display(counts.get('pending_original_tables'))} pending")
    return {"text": text, "updated": _timestamp(counts.get("as_of")),
            "scope": str(counts.get("scope") or "Retained original job identities; whole-master coverage remains a separate measure.")}


def _advancement_time(record):
    value = record.get("last_advancement_utc") or _mapping(record.get("advancement")).get("last_advancement_utc")
    last, checkpoint = _datetime(value), _datetime(record.get("updated_utc"))
    result = _timestamp(value)
    if last is not None and checkpoint is not None and last <= checkpoint:
        result += f"; {_age((checkpoint - last).total_seconds())} elapsed through this checkpoint"
    return result


def _owner_action_summary(record):
    action = _mapping(record.get("owner_action"))
    summary = str(action.get("summary") or "").strip()
    if summary:
        prefix = "Required: " if action.get("required") is True else ""
        link = _safe_link(action.get("link"))
        question = action.get("question_id")
        if link is None and isinstance(question, str) and re.fullmatch(r"[A-Za-z0-9_-]+", question):
            link = "QUESTIONS.md#" + question.lower()
        return prefix + summary + (f" [Decision]({link})." if link else "")
    state = str(record.get("state") or "")
    if state == "blocked_budget":
        return "Change the total allowance with `substancenet budget`, then resume the same run with `substancenet resume`, or explicitly start a new run. Saving a budget does not start work. Routine development and deterministic work remain authorized. [Owner commands](MASTER.md#owner-commands)."
    if state in {"waiting_for_owner", "blocked_owner", "paused_by_owner"}:
        return "Review the recorded owner question or run control. [Open questions](QUESTIONS.md#open-questions) · [Directions](OVERRIDES.md#current-owner-directions)."
    return "No required owner decision is identified by this checkpoint. [Open questions](QUESTIONS.md#open-questions)."


def _owner_input_summary(record):
    receipt = _mapping(record.get("owner_inputs"))
    if not receipt:
        return "No instruction receipt was recorded in this checkpoint; runtime application is unverified."
    parts = []
    if receipt.get("revision"):
        parts.append("Fetched revision: `" + str(receipt["revision"]) + "`")
    if receipt.get("received_utc"):
        parts.append("Received: " + _timestamp(receipt["received_utc"]))
    parts.append("Settings: " + str(receipt.get("settings_state") or "not recorded"))
    parts.append("Instructions: " + str(receipt.get("instructions_state") or "not recorded"))
    instruction_ids = [str(value) for value in _items(receipt.get("instruction_ids")) if value]
    if instruction_ids:
        parts.append("Instruction IDs: " + ", ".join(instruction_ids))
    for key, label in (("reviewed_utc", "Reviewed"), ("applied_utc", "Applied")):
        if receipt.get(key):
            parts.append(label + ": " + _timestamp(receipt[key]))
    if receipt.get("note"):
        parts.append(str(receipt["note"]))
    evidence = _evidence_links(receipt.get("evidence_paths"))
    if evidence:
        parts.append("Application evidence: " + evidence)
    return ". ".join(parts) + ". Receipt and review alone do not establish applied behavior."


def _control_receipt_summary(record):
    controls = _mapping(record.get("master_owner_controls"))
    if not controls.get("revision"):
        return "No command-control application receipt was recorded in this checkpoint."
    fields = [str(value) for value in _items(controls.get("local_fields"))]
    text = "Applied at " + _timestamp(controls.get("applied_utc")) + ". "
    text += ("Local owner settings: " + ", ".join(fields) + ". " if fields else
             "No local owner settings override GitHub. ")
    return text + "Use `substancenet controls` to compare current requests with this receipt."


def _blocker_age(record):
    since = _datetime(record.get("issue_since_utc"))
    checkpoint = _datetime(record.get("updated_utc"))
    if since is not None and checkpoint is not None and since <= checkpoint:
        return f"Recorded since {_timestamp(record['issue_since_utc'])}; unchanged for {_age((checkpoint - since).total_seconds())} at this checkpoint"
    return "Duration not recorded; this checkpoint does not establish when the blocker began"


def _milestone_rows(record, summary):
    known = {}
    supplied = record.get("milestones")
    if isinstance(supplied, dict):
        known = {name: _mapping(value) for name, value in supplied.items()}
    else:
        known = {item.get("id"): item for item in _items(supplied) if isinstance(item, dict) and item.get("id")}
    defaults = [
        ("native_outputs", "Usable source-native outputs", "Batch outputs exist; see the separate coverage record" if summary["has_outputs"] else "No complete output coverage recorded"),
        ("coverage_provenance", "Native row and source-document links", summary["inventory"]),
        ("access_interface", "Read-only access interface", summary["read_only_access"]),
        ("linked_package", "Master and sibling source documents", summary["final_assembly"]),
    ]
    rows = []
    verified = _mapping(record.get("master_product_verification"))
    for identifier, label, fallback in defaults:
        item = known.get(identifier, {})
        state = str(item.get("state") or "").strip()
        detail = str(item.get("detail") or "").strip()
        text = ": ".join(value for value in (state, detail) if value) or fallback
        if (identifier in {"linked_package", "access_interface"}
                and verified.get("scope") == "private_master_parquet_and_source_documents"
                and verified.get("state") in {"master_ready", "complete"}):
            text = fallback
        evidence = _evidence_links(item.get("evidence_paths"))
        rows.append((label, text, evidence or "Not separately recorded"))
    return rows


def status_summary(record, expected_census_counts=None, *, now=None):
    """Normalize a private saved state or published progress record without I/O.

    An optional final-product estimate is accepted only with its explicit scope,
    range, explanation and repository evidence links. Missing evidence remains
    unknown. ``advancement`` records an explicit interval and canonical outcomes.
    """
    record = _mapping(record)
    source_names = _mapping(record.get("source_names"))
    engine = _mapping(record.get("engine"))
    counts = _mapping(record.get("counts", engine.get("counts")))
    resources = _mapping(record.get("resources"))
    settings = _mapping(record.get("settings"))
    expected = _mapping(expected_census_counts or record.get("expected_census_counts"))
    coverage = _mapping(record.get("coverage", engine.get("coverage")))
    active = _count(resources.get("active_workers"))
    requested = _count(resources.get("requested_workers", settings.get("requested_workers")))
    ceiling = _count(resources.get("configured_workers", settings.get("max_workers")))
    current_engine = (active is not None and active > 0 and
                      (not record.get("current_operation_id") or
                       engine.get("operation_id") == record.get("current_operation_id")))
    activity = (engine.get("activity") if current_engine else None) or record.get("activity") or "Not reported"
    converted, reused = (_count(counts.get(name)) for name in ("converted_tables", "reused_parquet_tables"))
    validated = converted + reused if converted is not None and reused is not None else None
    batch_total = _count(counts.get("known_batch_tables"))
    batch = (f"{_fraction(validated, batch_total)} validated; "
             f"{_display(converted)} converted, {_display(reused)} reused in batch journals")
    failed, held = (_count(counts.get(name)) for name in ("failed_tables", "held_tables"))
    attention = failed + held if failed is not None and held is not None else None
    unresolved = (f"{_display(attention)} need attention: {_display(failed)} failed, {_display(held)} held; "
                  f"{_display(counts.get('pending_batch_tables'))} pending, "
                  f"{_display(counts.get('running_tables'))} running, "
                  f"{_display(counts.get('output_written_tables'))} awaiting validation")
    inventory_total = _count(expected.get("tables", coverage.get("catalog_tables_expected")))
    inventory = (f"{_display(inventory_total)} frozen catalog entries; "
                 "whole-master coverage has not been reconciled")
    accounted = _count(coverage.get("catalog_tables_accounted"))
    reported_total = _count(coverage.get("catalog_tables_expected"))
    reconciled = (coverage.get("state") in RECONCILED_STATES and accounted is not None
                  and reported_total is not None and reported_total == inventory_total and accounted <= reported_total)
    if reconciled:
        inventory = f"{_fraction(accounted, reported_total)} catalog entries accounted for; inventory coverage reconciled"
    conversion_workers = (f"{_display(active)} active / {_display(requested)} requested; "
                          f"ceiling {_display(ceiling)}, admitted {_display(resources.get('admitted_workers'))}")
    reason = resources.get("throttling_reason")
    if reason:
        conversion_workers += ". " + str(reason).rstrip(".")
    elif active == 0:
        conversion_workers += ". No idle reason reported"
    repair = _mapping(record.get("repair_agents"))
    if repair:
        repair_agents = (f"{_display(repair.get('active'))} active / {_display(repair.get('requested'))} requested; "
                         f"ceiling {_display(repair.get('ceiling'))}; "
                         f"{_display(repair.get('queued'))} queued, "
                         f"{_display(repair.get('ready'))} returned for coordinator, "
                         f"{_display(repair.get('blocked'))} blocked task records")
        if repair.get("reason"):
            repair_agents += ". " + str(repair["reason"]).rstrip(".")
    else:
        repair_agents = "Not reported; this checkpoint has no repair-agent telemetry"
    size = _number(counts.get("bytes_written"))
    output = f"{_display(counts.get('records_written'))} records; "
    output += f"{size / 2**30:.2f} GiB in batch outputs" if size is not None else "output size unknown"
    stage = _count(record.get("step", engine.get("stage")))
    tasks = []
    if active:
        for worker in _items(record.get("workers", engine.get("workers"))):
            if isinstance(worker, dict) and worker.get("state") == "running":
                tasks.append("Conversion: " + str(worker.get("task_id", "unnamed task")) +
                             " — " + str(worker.get("activity") or "running"))
    for task in _items(repair.get("tasks")):
        if isinstance(task, dict) and task.get("state") in {"running", "starting"}:
            tasks.append("Repair: " + str(task.get("task_id", "unnamed task")) +
                         " — " + _source_label(task.get("activity") or task.get("description") or "running", source_names))
    returned_repairs, blocked_repairs = [], []
    for task in _items(repair.get("tasks")):
        if not isinstance(task, dict):
            continue
        detail = (_source_label(task.get("activity") or task.get("task_id") or "Repair", source_names) + ": " +
                  str(task.get("reason") or "Reason not reported"))
        if task.get("state") in {"ready", "awaiting_integration"}:
            returned_repairs.append(detail)
        elif task.get("state") == "blocked":
            blocked_repairs.append(detail)
    blockers, family_outcomes = [], []
    family_counts = _items(record.get("family_outcomes", engine.get("family_outcomes")))
    for item in family_counts:
        if isinstance(item, dict):
            family_outcomes.append(item)
    for issue in _items(record.get("issues", engine.get("issues"))):
        if not isinstance(issue, dict) or not issue.get("message"):
            continue
        text = _source_label(issue.get("family") or issue.get("task_id") or "Task", source_names) + ": " + str(issue["message"])
        if text not in blockers:
            blockers.append(text)
    originals = None
    if "raw_objects_packaged" in counts or "raw_objects_total" in counts:
        originals = f"{_fraction(_count(counts.get('raw_objects_packaged')), _count(counts.get('raw_objects_total')))} originals packaged"
    summary = {
        "state": str(record.get("state", "unknown")), "stage": stage,
        "stage_name": STAGE_NAMES.get(stage, "Stage not reported"), "updated": _timestamp(record.get("updated_utc")),
        "age": _checkpoint_age(record, now), "activity": str(activity), "batch": batch,
        "unresolved": unresolved, "inventory": inventory, "conversion_workers": conversion_workers,
        "repair_agents": repair_agents, "output": output, "originals": originals, "budget": _budget_summary(record),
        "remaining": str(record.get("remaining") or "Not reported"),
        "next_milestone": str(record.get("next_milestone") or record.get("remaining") or "Not recorded"),
        "next_milestone_label": "Next milestone" if record.get("next_milestone") else "Last recorded plan",
        "issue": str(record.get("issue") or record.get("progress_read_issue") or "None reported"),
        "issue_age": _blocker_age(record), "owner_action": _owner_action_summary(record),
        "owner_inputs": _owner_input_summary(record),
        "control_receipt": _control_receipt_summary(record),
        "publication": str(_mapping(record.get("publication")).get("state", "not yet confirmed")),
        "package": str(record.get("publication_preparation", engine.get("publication_preparation")) or "Not reported"),
        "tasks": tasks, "blockers": blockers, "returned_repairs": returned_repairs,
        "blocked_repairs": blocked_repairs, "family_outcomes": family_outcomes,
        "has_outputs": bool(validated or size), "estimate": _estimate_summary(record, reconciled),
        "file_coverage": _file_coverage_summary(record),
        "final_assembly": _delivery_component(record, "linked_package", "No completed master/source-document assembly recorded"),
        "read_only_access": _delivery_component(record, "access_interface", "No completed read-only access demonstration recorded"),
        "advancement": _advancement_summary(record),
        "original_outcomes": _original_outcome_summary(record),
        "outcome_tracking_issue": str(record.get("original_outcome_tracking_issue") or ""),
        "last_advancement": _advancement_time(record),
    }
    summary["milestones"] = _milestone_rows(record, summary)
    return summary


def render_terminal(record, expected_census_counts=None, *, now=None):
    summary = status_summary(record, expected_census_counts, now=now)
    lines = [f"MASTER {summary['state']} | {summary['stage_name']}",
             "Checkpoint: " + summary["updated"] + "; " + summary["age"],
             "File processing: " + summary["file_coverage"]["value"],
             "File states: " + summary["file_coverage"]["detail"],
             "Final assembly: " + summary["final_assembly"] + "; access: " + summary["read_only_access"],
             "Current: " + summary["activity"], "Conversion workers: " + summary["conversion_workers"],
             "Repair agents: " + summary["repair_agents"], "Advancement: " + summary["advancement"]["text"],
             "Interval: " + summary["advancement"]["interval"], "Issue: " + summary["issue"],
             "Last recorded advancement: " + summary["last_advancement"],
             "Budget: " + summary["budget"], summary["next_milestone_label"] + ": " + summary["next_milestone"],
             "Tracked batch jobs: " + summary["batch"], "Batch remaining: " + summary["unresolved"],
             "Whole collection: " + summary["inventory"], "Outputs: " + summary["output"],
             f"GitHub: {summary['publication']}; originals/upload package: {summary['package']}"]
    if summary["estimate"]["available"] or not summary["file_coverage"]["available"]:
        lines.insert(5, "Overall completion: " + summary["estimate"]["value"])
    if summary["file_coverage"]["issue"]:
        lines.append("File coverage refresh: " + summary["file_coverage"]["issue"])
    models = _mapping(record.get("model_policy"))
    if models.get("supervisor_model") or models.get("repair_model"):
        lines.append("Models: supervisor " + str(models.get("supervisor_model") or "not recorded") +
                     "; engineering " + str(models.get("repair_model") or "not recorded"))
    if summary["originals"]:
        lines.append("Packaging: " + summary["originals"])
    if record.get("master_owner_controls"):
        lines.append("Owner controls: " + summary["control_receipt"])
    if summary["outcome_tracking_issue"]:
        lines.append("Outcome measurement retained; refresh failed: " + summary["outcome_tracking_issue"])
    lines.extend(summary["tasks"])
    lines.extend("Returned engineering result: " + value for value in summary["returned_repairs"][:4])
    return "\n".join(lines)


def _cell(value):
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def _table(rows, headers=("Measure", "Status")):
    return ("| " + " | ".join(headers) + " |\n|" + "---|" * len(headers) + "\n" +
            "\n".join("| " + " | ".join(_cell(value) for value in row) + " |" for row in rows) + "\n")


def render_markdown(record, expected_census_counts=None, *, now=None):
    """Render the detailed evidence report without clock-relative freshness text."""
    record = _mapping(record)
    summary = status_summary(record, expected_census_counts, now=now)
    estimate, advancement = summary["estimate"], summary["advancement"]
    text = ("# SubstanceNet Parquet master progress\n\n" +
            f"Recorded state: **{summary['state']}**. Stage: **{summary['stage_name']}**.\n\n" +
            f"Checkpoint: **{summary['updated']}**. This is a saved observation; live process state is unverified.\n\n" +
            f"**Final product:** {FINAL_PRODUCT}\n\n" +
            f"**Current work at checkpoint:** {summary['activity']}\n\n" +
            f"**{summary['next_milestone_label']}:** {summary['next_milestone']}\n\n" +
            "[Dashboard](STATUS.md) · [Open questions](QUESTIONS.md#open-questions) · "
            "[Owner directions](OVERRIDES.md#current-owner-directions)\n")
    file_coverage = summary["file_coverage"]
    text += "\n## File processing estimate\n\n**" + file_coverage["value"] + ".** " + file_coverage["detail"] + ".\n"
    if file_coverage["available"]:
        text += "\n" + file_coverage["basis"] + "\n\nMeasured at " + file_coverage["updated"] + ".\n"
        text += "\n" + _table(file_coverage["rows"])
        if file_coverage["limitations"]:
            text += "\n" + "\n".join("- " + value for value in file_coverage["limitations"]) + "\n"
    if file_coverage["issue"]:
        text += "\n**Refresh issue:** " + file_coverage["issue"] + ". The last measured file coverage is retained.\n"
    text += "\n**Final assembly:** " + summary["final_assembly"] + ". **Read-only access:** " + summary["read_only_access"] + ".\n"
    text += "\n## Overall completion estimate\n\n**" + estimate["value"] + ".** " + estimate["basis"] + "\n"
    if estimate["missing"]:
        text += "\nMissing evidence from retained state:\n\n" + "\n".join("- " + item + "." for item in estimate["missing"]) + "\n"
        text += "\nThe next estimate should use the existing census, conversion receipts, remaining engineering work and release milestones. No new census or payload scan is needed to establish this reporting basis.\n"
    if estimate["assumptions"]:
        text += "\nAssumptions and uncertainty:\n\n" + "\n".join("- " + item for item in estimate["assumptions"]) + "\n"
    if estimate["evidence"]:
        text += "\nEstimate evidence: " + estimate["evidence"] + ".\n"
    if estimate["available"] and estimate["updated"] != "unknown":
        text += "\nEstimate recorded: " + estimate["updated"] + ".\n"
    text += "\n## Deliverable milestones\n\n" + _table(summary["milestones"], ("Component", "Recorded state", "Evidence"))
    text += "\n## Recent advancement\n\n**Interval:** " + advancement["interval"] + ".\n\n" + advancement["text"] + "\n"
    text += "\n**Last recorded advancement:** " + summary["last_advancement"] + ".\n"
    if summary["outcome_tracking_issue"]:
        text += "\n**Measurement refresh failed:** " + summary["outcome_tracking_issue"] + ". The displayed interval and original-task counts are retained measurements; they do not establish current advancement.\n"
    if advancement["details"]:
        text += "\n" + "\n".join("- " + item for item in advancement["details"]) + "\n"
    text += "\n" + advancement["note"] + "\n"
    if advancement["evidence"]:
        text += "\nEvidence: " + advancement["evidence"] + ".\n"
    text += "\n## Worker assignments\n\n" + _table([
        ("Conversion workers", summary["conversion_workers"]), ("Engineering agents", summary["repair_agents"])])
    text += "\nWorker counts describe the checkpoint. Requested capacity is configuration. Returned reports still require integration.\n"
    if summary["tasks"]:
        text += "\n" + "\n".join("- " + value for value in summary["tasks"]) + "\n"
    else:
        text += "\nNo active assignments were recorded.\n"
    text += "\n## Blockers and owner action\n\n**Current blocker:** " + summary["issue"] + "\n\n" + summary["issue_age"] + ".\n\n"
    text += "**Owner action:** " + summary["owner_action"] + "\n"
    text += "\n### Owner instruction receipt\n\n" + summary["owner_inputs"] + "\n"
    text += "\n### Control application receipt\n\n" + summary["control_receipt"] + "\n"
    text += "\n[Owner commands](MASTER.md#owner-commands) · [GitHub settings](OVERRIDES.md#supervisor-settings).\n"
    if summary["returned_repairs"]:
        text += "\n### Returned engineering results\n\n" + "\n".join("- " + value for value in summary["returned_repairs"]) + "\n"
    if summary["blocked_repairs"]:
        text += "\n### Blocked engineering task records\n\nAttempts can overlap; these are not independently established source exclusions.\n\n"
        text += "\n".join("- " + value for value in summary["blocked_repairs"]) + "\n"
    if summary["blockers"]:
        text += "\n### Reported conversion failures and holds\n\nDistinct messages in the published issue sample; this is not a complete classification.\n\n"
        text += "\n".join("- " + value for value in summary["blockers"]) + "\n"
    text += "\n## Source-family outcomes\n\n"
    if summary["family_outcomes"]:
        rows = [(item.get("family", "unknown"), item.get("state", "unknown"), item.get("detail", "Not reported"))
                for item in summary["family_outcomes"]]
        text += _table(rows, ("Family", "State", "Evidence summary"))
    else:
        text += "A reconciled source-family outcome table was not retained in this checkpoint. The failure sample and engineering task list above are partial evidence; they are not family completion totals.\n"
    outcomes = summary["original_outcomes"]
    text += "\n## Original task outcomes\n\n" + outcomes["text"] + "\n\n**Measured at:** " + outcomes["updated"] + ".\n\n**Scope:** " + outcomes["scope"] + "\n"
    if summary["outcome_tracking_issue"]:
        text += "\nThis measurement could not be refreshed. See the [tracking issue](#recent-advancement) before treating these outcomes as current.\n"
    rows = [("Tracked batch jobs", summary["batch"]), ("Batch remaining", summary["unresolved"]),
            ("Whole collection", summary["inventory"]), ("Batch outputs", summary["output"])]
    if summary["originals"]:
        rows.append(("Originals packaged", summary["originals"]))
    text += "\n## Supporting counts\n\n" + _table(rows)
    text += "\nBatch totals describe journal jobs, including private pilots; they do not establish unique source-table coverage. Their percentage is not final-product completion. "
    text += "Physical conversion, provenance completeness, canonical coverage and public release disposition remain separate.\n"
    text += "\n## Budget and publication\n\n" + summary["budget"] + ".\n\n"
    text += f"GitHub publication recorded: **{summary['publication']}**. Package: {summary['package']}.\n"
    if record.get("run_id"):
        text += f"\nRun: `{record['run_id']}`. Budget epoch: `{record.get('budget_epoch', 'unknown')}`. Input revision: `{record.get('input_revision', 'unknown')}`.\n"
    if record.get("snapshot") and re.fullmatch(r"[A-Za-z0-9_-]+", str(record["snapshot"])):
        text += f"\n[Machine-readable checkpoint](master/{record['snapshot']}/progress.json).\n"
    return text


def render_status_block(record, expected_census_counts=None, *, now=None):
    """Return the compact owner dashboard inside its stable generated markers."""
    summary = status_summary(record, expected_census_counts, now=now)
    estimate, advancement = summary["estimate"], summary["advancement"]
    estimate_text = estimate["value"] + ". [Basis and missing evidence](MASTER_PROGRESS.md#overall-completion-estimate)."
    advancement_text = advancement["text"] + " [Interval and evidence](MASTER_PROGRESS.md#recent-advancement)."
    if summary["outcome_tracking_issue"]:
        advancement_text = "Outcome measurement could not refresh; the last measured interval is retained. [Tracking issue](MASTER_PROGRESS.md#recent-advancement)."
    elif summary["last_advancement"] != "unknown":
        advancement_text += " Last recorded advancement: " + summary["last_advancement"] + "."
    rows = [
        ("File processing", summary["file_coverage"]["value"] + ". [File counts and basis](MASTER_PROGRESS.md#file-processing-estimate)."),
        ("Final assembly", summary["final_assembly"]),
        ("Read-only access", summary["read_only_access"]),
        ("Conversion workers", summary["conversion_workers"]),
        ("Engineering agents", summary["repair_agents"]),
        ("Recent advancement", advancement_text),
        ("Blocker", summary["issue"] + " [Duration and actions](MASTER_PROGRESS.md#blockers-and-owner-action)."),
        ("Owner action", summary["owner_action"]),
        ("Budget", summary["budget"]),
    ]
    if estimate["available"] or not summary["file_coverage"]["available"]:
        rows.insert(1, ("Overall completion", estimate_text))
    return (STATUS_START + "\n## Parquet master\n\n" +
            f"**Final product:** {FINAL_PRODUCT}\n\n" +
            f"**Recorded state:** {summary['state']}. **Stage:** {summary['stage_name']}.\n\n" +
            f"**Checkpoint:** {summary['updated']}. Saved observation; live process state is unverified.\n\n" +
            f"**Work at checkpoint:** {summary['activity']}\n\n" + _table(rows) +
            f"\n**{summary['next_milestone_label']}:** {summary['next_milestone']}\n\n" +
            "[Milestones](MASTER_PROGRESS.md#deliverable-milestones) · "
            "[Worker assignments](MASTER_PROGRESS.md#worker-assignments) · "
            "[Source-family outcomes](MASTER_PROGRESS.md#source-family-outcomes) · "
            "[Failures and holds](MASTER_PROGRESS.md#blockers-and-owner-action) · "
            "[Supporting counts](MASTER_PROGRESS.md#supporting-counts) · "
            "[Owner commands](MASTER.md#owner-commands)\n" + STATUS_END)


def merge_status_block(original, block):
    """Replace only the generated section, retaining owner text byte for byte.

    Ambiguous/malformed markers are an error, so a report refresh cannot silently
    consume owner content. A first report appends its block without rewriting it.
    """
    if original.count(STATUS_START) == original.count(STATUS_END) == 0:
        return original + "\n\n" + block + "\n"
    if original.count(STATUS_START) != 1 or original.count(STATUS_END) != 1:
        raise ValueError("STATUS.md has incomplete or repeated master markers; preserve the owner content and repair the markers first.")
    start, end = original.index(STATUS_START), original.index(STATUS_END)
    if end < start:
        raise ValueError("STATUS.md master markers are reversed; preserve owner content.")
    return original[:start] + block + original[end + len(STATUS_END):]


QUESTION_START = "<!-- substancenet-census-questions:start -->"
QUESTION_END = "<!-- substancenet-census-questions:end -->"


def _question_block(text):
    if text.count(QUESTION_START) == text.count(QUESTION_END) == 0:
        return None
    if text.count(QUESTION_START) != 1 or text.count(QUESTION_END) != 1:
        raise ValueError("QUESTIONS.md has incomplete or repeated managed markers; preserve owner content.")
    start, end = text.index(QUESTION_START), text.index(QUESTION_END)
    if end < start:
        raise ValueError("QUESTIONS.md has reversed managed markers; preserve owner content.")
    return start + len(QUESTION_START), end


def _question_lines(text):
    """Yield non-fenced Markdown lines with their exact character offsets."""
    fence, offset = None, 0
    for line in text.splitlines(keepends=True):
        match = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})", line)
        if match:
            token = match.group(1)
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
        elif fence is None:
            yield offset, line
        offset += len(line)


def _question_sections(text):
    headings = []
    for offset, line in _question_lines(text):
        match = re.match(r"^#{2,6}[ \t]+(Q-\d{3,})\b", line)
        if match:
            headings.append((match.group(1), offset))
    if len({identifier for identifier, _ in headings}) != len(headings):
        raise ValueError("Repeated question IDs in a managed block are ambiguous; preserve owner content.")
    return [(identifier, start, headings[index + 1][1] if index + 1 < len(headings) else len(text))
            for index, (identifier, start) in enumerate(headings)]


def _resolve_question_section(section, resolution):
    status, resolution_field, answer_started = None, None, False
    for offset, line in _question_lines(section):
        match = re.match(r"^[ \t]{0,3}\*\*(Status|Resolution|Answer|Owner answer|Decision):\*\*[ \t]*([^\r\n]*)", line, re.I)
        if not match:
            continue
        field = match.group(1).lower()
        value_start, value_end = offset + match.start(2), offset + match.end(2)
        if field in {"answer", "owner answer", "decision"}:
            answer_started = True
        elif field == "status" and not answer_started and status is None:
            status = (value_start, value_end)
        elif field == "resolution":
            if resolution_field is not None:
                raise ValueError("Multiple runtime Resolution fields are ambiguous; preserve owner content.")
            resolution_field = (value_start, value_end)
    replacement = " ".join(str(resolution).splitlines()).strip()
    if not replacement:
        raise ValueError("Record a nonempty resolution for the selected question.")
    edits = []
    if status:
        edits.append((*status, "resolved"))
    if resolution_field:
        edits.append((*resolution_field, replacement))
    for start, end, value in sorted(edits, reverse=True):
        section = section[:start] + value + section[end:]
    additions = []
    if status is None:
        additions.append("**Status:** resolved")
    if resolution_field is None:
        additions.append("**Resolution:** " + replacement)
    if additions:
        # Insert runtime fields after the heading. Existing multiline owner
        # answers and trailing commentary remain byte-for-byte unchanged.
        heading_end = section.find("\n")
        heading_end = len(section) if heading_end < 0 else heading_end + 1
        section = section[:heading_end] + "\n" + "\n\n".join(additions) + "\n" + section[heading_end:]
    return section


def merge_question_sections(existing, rendered, updated_identifier=None, resolution=None):
    """Preserve owner questions/answers while adding generated questions.

    ``rendered`` is the existing controls renderer's proposal. Cached answers,
    regenerated prompts, and all proposed edits outside the managed markers are
    ignored. An explicit resolution changes only Status/Resolution for one Q ID.
    The question registry remains responsible for ID allocation and resolution.
    """
    if (updated_identifier is None) != (resolution is None):
        raise ValueError("An explicit question update requires both identifier and resolution.")
    existing_bounds, rendered_bounds = _question_block(existing), _question_block(rendered)
    if rendered_bounds is None:
        raise ValueError("The proposed question render has no managed block.")
    proposed = rendered[slice(*rendered_bounds)]
    proposal_sections = _question_sections(proposed)
    existing_ids = {identifier for identifier, _, _ in _question_sections(existing)}
    current = existing[slice(*existing_bounds)] if existing_bounds else ""
    new_sections = [proposed[start:end] for identifier, start, end in proposal_sections if identifier not in existing_ids]
    if existing_bounds is None:
        first_question = proposal_sections[0][1] if proposal_sections else len(proposed)
        current = proposed[:first_question]
    for section in new_sections:
        current += ("" if current.endswith("\n\n") else "\n" if current.endswith("\n") else "\n\n") + section
    if updated_identifier is not None:
        target = next(((start, end) for identifier, start, end in _question_sections(current)
                       if identifier == updated_identifier), None)
        if target is None:
            raise ValueError("The selected question is absent from the managed operational queue; preserve archived rulings.")
        start, end = target
        current = current[:start] + _resolve_question_section(current[start:end], resolution) + current[end:]
    if existing_bounds:
        start, end = existing_bounds
        return existing[:start] + current + existing[end:]
    return existing + "\n\n" + QUESTION_START + current + QUESTION_END + "\n"
