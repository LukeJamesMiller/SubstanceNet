"""Shared human-readable reports for saved master checkpoints.

Batch jobs, frozen catalog entries, and repair agents have different scopes.
Only an explicit ``coverage`` object with ``state='reconciled'`` (or a passed /
complete state) and catalog counts establishes reconciled inventory coverage.
This formatter never scans data, infers coverage from output-file counts, or
turns a saved worker count into a claim about the current process state.
"""
from datetime import datetime, timezone
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


STAGE_NAMES = {
    1: "Freeze and index inputs",
    2: "Implement readers",
    3: "Convert native tables",
    4: "Account for tables and provenance",
    5: "Assemble linked package",
    6: "Prepare release",
}


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _source_label(text, names):
    match = re.search(r"row-(\d+)(?:-[a-z-]+)?", str(text))
    name = names.get(str(int(match.group(1)))) if match else None
    return str(text).replace(match.group(0), name + " (" + match.group(0) + ")", 1) if name and name not in str(text) else str(text)


def _count(value):
    return value if type(value) is int and value >= 0 else None


def _number(value):
    return value if type(value) in (int, float) and value >= 0 else None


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


def _updated(record, now):
    value = record.get("updated_utc")
    try:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        try:
            local = stamp.astimezone(ZoneInfo("America/Chicago"))
        except ZoneInfoNotFoundError:
            local = stamp.astimezone(timezone.utc)
        elapsed = (current - stamp).total_seconds()
        interval = _number(_mapping(record.get("settings")).get("github_seconds")) or 300
        age = f"{_age(elapsed)} ago"
        if elapsed > max(120, 2 * interval):
            age += "; stale checkpoint, live state unverified"
        elif elapsed < -60:
            age = "checkpoint timestamp is ahead of this clock"
        return f"{local:%Y-%m-%d %H:%M:%S %Z} ({age})"
    except (TypeError, ValueError, OverflowError):
        return "unknown; live state unverified"


def status_summary(record, expected_census_counts=None, *, now=None):
    """Normalize either the private saved state or published progress JSON.

    ``repair_agents`` may provide active/requested/ceiling counts, a reason,
    and a ``tasks`` list. Missing repair telemetry remains unknown. ``now`` is
    an optional aware datetime for deterministic rendering of checkpoint age.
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
    reconciled = coverage.get("state") in {
        "reconciled", "passed", "passed_with_limitations", "complete", "complete_with_limitations"}
    if (reconciled and accounted is not None and reported_total is not None
            and reported_total == inventory_total and accounted <= reported_total):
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
                         f"{_display(repair.get('ready'))} ready for coordinator, "
                         f"{_display(repair.get('blocked'))} blocked")
        if repair.get("reason"):
            repair_agents += ". " + str(repair["reason"]).rstrip(".")
    else:
        repair_agents = "Not reported; this checkpoint has no repair-agent telemetry"
    spending = _mapping(record.get("spending"))
    remaining = _number(spending.get("remaining_usd"))
    if remaining is None:
        limits = []
        for prefix, setting in (("run", "budget_usd"), ("project", "project_budget_usd")):
            values = [_number(settings.get(setting)), _number(spending.get(prefix + "_usd")),
                      _number(spending.get(prefix + "_reserved_usd", 0))]
            if all(value is not None for value in values):
                limits.append(max(0, values[0] - values[1] - values[2]))
        if len(limits) == 2:
            remaining = min(limits)
    budget = (f"Run {_money(spending.get('run_usd'))} / {_money(settings.get('budget_usd'))}; "
              f"{_money(remaining)} available this run. "
              f"Project {_money(spending.get('project_usd'))} / {_money(settings.get('project_budget_usd'))}; "
              f"reserved {_money(spending.get('project_reserved_usd'))}")
    size = _number(counts.get("bytes_written"))
    output = f"{_display(counts.get('records_written'))} records; "
    output += f"{size / 2**30:.2f} GiB in batch outputs" if size is not None else "output size unknown"
    stage = _count(record.get("step", engine.get("stage")))
    tasks = []
    if active:
        for worker in record.get("workers", engine.get("workers", [])) or []:
            if isinstance(worker, dict) and worker.get("state") == "running":
                tasks.append("Conversion: " + str(worker.get("task_id", "unnamed task")) +
                             " — " + str(worker.get("activity") or "running"))
    for task in repair.get("tasks", []) or []:
        if isinstance(task, dict) and task.get("state") in {"running", "starting"}:
            tasks.append("Repair: " + str(task.get("task_id", "unnamed task")) +
                         " — " + _source_label(task.get("activity") or task.get("description") or "running", source_names))
    blocked_repairs = [
        _source_label(task.get("activity") or task.get("task_id") or "Repair", source_names) + ": " +
        str(task.get("reason") or "Reason not reported")
        for task in repair.get("tasks", []) or [] if isinstance(task, dict) and task.get("state") == "blocked"][:3]
    blockers = []
    for issue in record.get("issues", engine.get("issues", [])) or []:
        if not isinstance(issue, dict) or not issue.get("message"):
            continue
        text = _source_label(issue.get("family") or issue.get("task_id") or "Task", source_names) + ": " + str(issue["message"])
        if text not in blockers:
            blockers.append(text)
        if len(blockers) == 3:
            break
    originals = None
    if "raw_objects_packaged" in counts or "raw_objects_total" in counts:
        originals = f"{_fraction(_count(counts.get('raw_objects_packaged')), _count(counts.get('raw_objects_total')))} originals packaged"
    return {"state": str(record.get("state", "unknown")), "stage": stage,
            "stage_name": STAGE_NAMES.get(stage, "Stage not reported"), "updated": _updated(record, now),
            "activity": str(activity), "batch": batch, "unresolved": unresolved, "inventory": inventory,
            "conversion_workers": conversion_workers, "repair_agents": repair_agents,
            "output": output, "originals": originals, "budget": budget,
            "remaining": str(record.get("remaining") or "Not reported"),
            "issue": str(record.get("issue") or record.get("progress_read_issue") or "None reported"),
            "publication": str(_mapping(record.get("publication")).get("state", "not yet confirmed")),
            "package": str(record.get("publication_preparation", engine.get("publication_preparation")) or "Not reported"),
            "tasks": tasks, "blockers": blockers, "blocked_repairs": blocked_repairs}


def render_terminal(record, expected_census_counts=None, *, now=None):
    summary = status_summary(record, expected_census_counts, now=now)
    lines = [f"MASTER {summary['state']} | stage {_display(summary['stage'])}/6: {summary['stage_name']}",
             "Checkpoint: " + summary["updated"], "Current: " + summary["activity"],
             "Tracked batch jobs: " + summary["batch"], "Batch remaining: " + summary["unresolved"],
             "Whole collection: " + summary["inventory"], "Conversion workers: " + summary["conversion_workers"],
             "Repair agents: " + summary["repair_agents"], "Outputs: " + summary["output"],
             "Budget: " + summary["budget"], "Next: " + summary["remaining"], "Issue: " + summary["issue"],
             f"GitHub: {summary['publication']}; package: {summary['package']}"]
    if summary["originals"]:
        lines.insert(9, "Packaging: " + summary["originals"])
    lines.extend(summary["tasks"])
    lines.extend("Coordinator repair action: " + value for value in summary["blocked_repairs"])
    lines.extend("Reported blocker (sample): " + value for value in summary["blockers"])
    return "\n".join(lines)


def _cell(value):
    return str(value).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def render_markdown(record, expected_census_counts=None, *, now=None):
    summary = status_summary(record, expected_census_counts, now=now)
    rows = [("Tracked batch jobs", summary["batch"]), ("Batch remaining", summary["unresolved"]),
            ("Whole collection", summary["inventory"]), ("Conversion workers", summary["conversion_workers"]),
            ("Repair agents", summary["repair_agents"]), ("Outputs", summary["output"]), ("Budget", summary["budget"])]
    if summary["originals"]:
        rows.append(("Packaging", summary["originals"]))
    text = ("# SubstanceNet Parquet master progress\n\n" +
            f"State: **{summary['state']}**. Stage **{_display(summary['stage'])}/6: {summary['stage_name']}**.\n\n" +
            f"Checkpoint: {summary['updated']}\n\n**Current work:** {summary['activity']}\n\n" +
            "| Measure | Status |\n|---|---|\n" +
            "\n".join(f"| {label} | {_cell(value)} |" for label, value in rows) +
            "\n\nBatch totals cover the tracked conversion jobs. Separately staged reuse and schema-only "
            "references require their own catalog dispositions. The batch percentage is not the whole-master percentage.\n\n" +
            f"**Next:** {summary['remaining']}\n\n**Issue:** {summary['issue']}\n")
    if summary["tasks"]:
        text += "\n## Active assignments\n\n" + "\n".join("- " + value for value in summary["tasks"]) + "\n"
    if summary["blockers"]:
        text += "\n## Reported blockers\n\nSample from the published issue list; not a full classification.\n\n"
        text += "\n".join("- " + value for value in summary["blockers"]) + "\n"
    if summary["blocked_repairs"]:
        text += "\n## Repair tasks requiring coordinator action\n\n"
        text += "\n".join("- " + value for value in summary["blocked_repairs"]) + "\n"
    text += f"\nGitHub publication: **{summary['publication']}**. Package: {summary['package']}.\n"
    if record.get("run_id"):
        text += f"\nRun: `{record['run_id']}`. Input revision: `{record.get('input_revision', 'unknown')}`.\n"
    if record.get("snapshot"):
        text += f"\n[Machine-readable progress](master/{record['snapshot']}/progress.json).\n"
    return text


def render_status_block(record, expected_census_counts=None, *, now=None):
    """Return the replaceable STATUS.md block, including its existing markers."""
    summary = status_summary(record, expected_census_counts, now=now)
    return ("<!-- substancenet-master:start -->\n## Parquet master\n\n" +
            f"State: **{summary['state']}**. Checkpoint: {summary['updated']}\n\n" +
            f"**Current:** {summary['activity']}\n\n" +
            f"- **Tracked jobs:** {summary['batch']}.\n" +
            f"- **Whole collection:** {summary['inventory']}.\n" +
            f"- **Conversion workers:** {summary['conversion_workers']}.\n" +
            f"- **Repair agents:** {summary['repair_agents']}.\n\n" +
            "[Work totals, blockers, assignments and spending](MASTER_PROGRESS.md)\n" +
            "<!-- substancenet-master:end -->")
