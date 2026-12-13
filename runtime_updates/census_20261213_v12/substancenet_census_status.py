"""Shared terminal/GitHub presentation of observed census work; no I/O."""
from __future__ import annotations

from collections.abc import Mapping


STAGES = (
    ("A", "Inventory"), ("B", "Native metadata"), ("C", "Relationships and catalog"),
    ("D", "Source contributions"), ("E", "Storage estimates"), ("F", "Snapshots and dispositions"),
)
COMPLETE = {"complete", "complete_with_limitations", "completed", "cached", "reused"}
ACTIVE = {"running", "repairing", "admitted", "writing", "measuring"}


def _text(value, limit=240):
    value = " ".join(str(value if value is not None else "unknown").split())
    return value if len(value) <= limit else value[:limit - 1] + "…"


def _cell(value):
    return _text(value).replace("|", "\\|")


def _number(value):
    return f"{value:,}" if isinstance(value, (int, float)) else "not fixed"


def _quantity(done, total, unit="tasks"):
    return f"{_number(done)} / {_number(total)} {unit}"


def _tasks(report):
    progress = report.get("task_progress") or {}
    values = progress.get("tasks", [])
    return list(values.values()) if isinstance(values, Mapping) else list(values)


def _stage_rows(report):
    tasks, finished = _tasks(report), set(report.get("stages_finished", []))
    active_worker_stages = set()
    for worker in report.get("workers", []):
        if worker.get("state") in COMPLETE:
            continue
        stage = worker.get("stage")
        if stage is None:
            # Source-pool workers from retained snapshots are named A-01/B-01.
            candidate = str(worker.get("worker_id", "")).split("-", 1)[0]
            stage = candidate if candidate in {"A", "B"} else None
        if stage:
            active_worker_stages.add(str(stage).split(" ", 1)[0])
    explicit = report.get("stage_states") or {}
    counts = report.get("counters") or {}
    for letter, title in STAGES:
        members = [task for task in tasks if task.get("stage") == letter]
        summary = (report.get("task_progress") or {}).get("by_stage", {}).get(letter, {})
        complete = sum(task.get("state") in COMPLETE for task in members) if members else summary.get("completed", summary.get("complete", 0))
        failed = sum(task.get("state") == "failed" for task in members) if members else summary.get("failed", 0)
        running = sum(task.get("state") in ACTIVE for task in members) if members else summary.get("running", summary.get("active", 0))
        running = bool(running or letter in active_worker_stages)
        total = len(members) if members else summary.get("total", 0)
        stated = explicit.get(letter, {})
        state = stated.get("state") if isinstance(stated, Mapping) else stated
        if not state:
            state = "complete" if letter in finished else "running" if running else "failed; repair pending" if failed else "awaiting validation" if total and complete == total else "queued" if total else "waiting"
            if letter == report.get("stage") and letter not in finished and not tasks and not summary:
                state = "running"
        detail = _quantity(complete, total) if total else ""
        if letter == "A":
            detail = _quantity(counts.get("sources_inventoried", 0), counts.get("sources_total"), "sources")
        elif letter == "B":
            detail = _quantity(counts.get("sources_profiled", 0), counts.get("data_sources_total"), "data sources")
        if members and failed:
            detail += f"; {failed} failed"
        if isinstance(stated, Mapping) and stated.get("reason"):
            detail += "; " + str(stated["reason"])
        yield letter, title, state, detail


def _agent(report):
    action = report.get("agent_action") or {}
    repair = report.get("repair") or {}
    if isinstance(action, str):
        return action
    state = action.get("state") or repair.get("state", "not started")
    message = action.get("message") or action.get("action") or repair.get("message")
    target = action.get("work_id") or action.get("active_work_id") or repair.get("active_packet")
    return _text("; ".join(str(value) for value in (state, message, "target " + str(target) if target else None) if value))


def _worker_rows(report):
    tasks = {task.get("work_id"): task for task in _tasks(report)}
    for worker in report.get("workers", []):
        work_id = worker.get("work_id") or worker.get("worker_id", "worker")
        task = {**tasks.get(work_id, {}), **worker}
        operation = task.get("operation") or task.get("message", "working")
        detail = task.get("artifact") or task.get("current_file") or task.get("source", "")
        progress = (_quantity(task.get("done"), task.get("total"), task.get("unit", "items"))
                    if task.get("done") is not None else "work count not yet reported")
        if task.get("progress_age_seconds") is not None:
            progress += f"; update {task['progress_age_seconds']:g}s ago"
        yield work_id, operation, detail, progress


def _capacity(report):
    capacity, resource = report.get("capacity") or {}, report.get("resource_observation") or {}
    memory = resource.get("memory") or {}
    active = len(report.get("workers", []))
    admitted = capacity.get("admitted_workers", report.get("configuration", {}).get("workers", "unknown"))
    description = f"{active} active / {admitted} admitted"
    if resource.get("process_resident_bytes") is not None:
        description += f"; RAM {resource['process_resident_bytes'] / 1024**3:.2f} GiB"
    if memory.get("unreserved_bytes") is not None:
        description += f"; unreserved {memory['unreserved_bytes'] / 1024**3:.2f} GiB"
    reasons = report.get("capacity_idle_reasons") or []
    if isinstance(reasons, str):
        reasons = [reasons]
    if reasons:
        description += "; idle: " + "; ".join(map(str, reasons))
    elif active == 0:
        description += "; idle reason: " + str(report.get("activity", "not reported"))
    return description


def _questions(report):
    values = report.get("questions") or (report.get("owner_controls") or {}).get("pending_questions", [])
    if isinstance(values, Mapping):
        values = values.values()
    return [_text((value.get("id", value.get("key", "Question")) + ": " + value.get("title", value.get("message", "Owner answer needed")))
                  if isinstance(value, Mapping) else value) for value in values]


def _issues(report):
    return [item for item in report.get("active_issues", []) if not item.get("resolved_utc")]


def _secondary(report):
    model, publication = report.get("model") or {}, report.get("publication") or {}
    confirmed = publication.get("last_confirmed") or {}
    cost = model.get("run_usd", model.get("run_spend_usd", model.get("run_cost_usd")))
    cost_text = f"${cost:.4f}" if isinstance(cost, (int, float)) else "not reported"
    return f"Run cost {cost_text}; model calls {report.get('census_model_calls', 0)}. GitHub {publication.get('state', 'pending')}; last confirmed {confirmed.get('time', confirmed.get('updated_utc', 'none'))}."


def _measurements(report):
    value = report.get("probe_allowance") or {}
    if value.get("planned_groups") is None:
        return "Measurement groups are not planned yet."
    return (f"{value.get('groups_completed', 0)}/{value['planned_groups']} groups complete; "
            f"{value.get('samples_attempted', 0)} sample attempts; {value.get('samples_measured', 0)} successful samples; "
            f"{value.get('groups_failed', value.get('failed_groups', value.get('failed', 0)))} failed groups; "
            f"{value.get('groups_pending', 0)} groups pending.")


def render_summary_markdown(report):
    """Compact STATUS block using only the supplied snapshot."""
    counts, tasks = report.get("counters") or {}, _tasks(report)
    completed = sum(task.get("state") in COMPLETE for task in tasks)
    failed = sum(task.get("state") == "failed" for task in tasks)
    active = sum(task.get("state") in ACTIVE for task in tasks)
    questions, issues = _questions(report), _issues(report)
    lines = [f"**Census: {_cell(report.get('state', 'unknown'))}** · Run `{_cell(report.get('run_id', 'unknown'))}` · Updated {_cell(report.get('updated_utc', 'unknown'))}", "",
             "| Stage | State | Completed / total |", "|---|---|---|"]
    lines.extend(f"| {letter} — {_cell(title)} | {_cell(state)} | {_cell(detail)} |" for letter, title, state, detail in _stage_rows(report))
    lines += ["", f"**Agent:** {_cell(_agent(report))}", "", f"**Current task:** {_cell(report.get('activity', 'not reported'))}", ""]
    if tasks:
        lines += [f"**Tasks:** {completed}/{len(tasks)} complete; {active} active; {failed} failed; {len(tasks)-completed-active-failed} queued or blocked.", ""]
    lines += [f"**Metadata:** {_quantity(counts.get('sources_profiled', 0), counts.get('data_sources_total'), 'data sources')}; {_quantity(counts.get('assets_profiled', 0), counts.get('assets_required'), 'applicable artifacts')}.", "",
              "**Measurements:** " + _measurements(report), "",
              f"**Attention:** {len(issues)} active issues; {len(questions)} unanswered questions. " + ("; ".join(_cell(value) for value in questions[:3]) if questions else "No owner answer currently requested."), "",
              f"**Capacity:** {_cell(_capacity(report))}", "", _secondary(report)]
    return "\n".join(lines)


def render_markdown(report):
    """Full PROGRESS page, including worker facts and owner controls."""
    lines = ["# Census progress", "", render_summary_markdown(report), "", "## Workers", "",
             "| Worker | Operation | Current file/source | Work completed / total |", "|---|---|---|---|"]
    workers = list(_worker_rows(report))
    lines.extend("| " + " | ".join(_cell(value) for value in row) + " |" for row in workers)
    if not workers:
        lines.append("| — | No worker active | See capacity/agent action above | — |")
    issues = _issues(report)
    lines += ["", "## Failures and repairs", "", f"Agent action: {_cell(_agent(report))}.", "",
              "| Issue | Affected work | Next action |", "|---|---|---|"]
    lines.extend(f"| {_cell(item.get('issue_id', item.get('kind', 'issue')))} | {_cell(item.get('message'))} | {_cell(item.get('next_action', 'Agent review pending'))} |" for item in issues)
    if not issues:
        lines.append("| — | No active failure recorded | Independent work continues |")
    lines += ["", "## Source progress", "", "| Row | Source | Inventory | Metadata | State |", "|---:|---|---|---|---|"]
    for source in report.get("sources", []):
        lines.append(f"| {source.get('row', '')} | {_cell(source.get('name', ''))} | {'complete' if source.get('inventory_complete') else 'pending'} | {'complete' if source.get('profile_complete') else 'pending'} | {_cell(source.get('state', 'pending'))} |")
    controls = report.get("owner_controls") or {}
    lines += ["", "## Questions and live controls", ""]
    questions = _questions(report)
    lines.extend("- " + _cell(question) for question in questions)
    if not questions:
        lines.append("No unanswered owner question is recorded.")
    lines += ["", f"Instructions: {_cell(controls.get('instructions_state', 'available through QUESTIONS.md and OVERRIDES.md'))}.", "",
              f"Control revision: `{_cell(controls.get('revision', 'unknown'))}`; applied: `{_cell(controls.get('applied_revision', 'unknown'))}`; pending application: {bool(controls.get('pending_application'))}.", "",
              "| Effective control | Value |", "|---|---|"]
    for key, value in sorted((controls.get("settings") or {}).items()):
        lines.append(f"| {_cell(key)} | {_cell(value)} |")
    final = report.get("state") in {"complete", "complete_with_limitations"}
    lines += ["", "## Findings", "", "[Final census report](REPORT.md) · [Evidence manifest](MANIFEST.json)" if final else "The final report for this run is not yet complete. [Available source summary](OVERVIEW.json) · [Metadata checkpoint](METADATA_CHECKPOINT.md)", "",
              "Stage counts describe completed work items; they are not an elapsed-time percentage."]
    return "\n".join(lines) + "\n"


def render_console(report):
    lines = [f"CENSUS {report.get('state', 'unknown')} | {report.get('updated_utc', 'unknown')}",
             f"Run: {report.get('run_id', 'unknown')} | snapshot: {report.get('snapshot', 'unknown')}", "Stages:"]
    lines.extend(f"  {letter} {title}: {state} | {detail}" for letter, title, state, detail in _stage_rows(report))
    lines += ["Agent: " + _agent(report), "Current: " + _text(report.get("activity", "not reported")), "Workers:"]
    workers = list(_worker_rows(report))
    lines.extend("  " + " | ".join(_text(value, 160) for value in row) for row in workers)
    if not workers:
        lines.append("  None active")
    issues, questions = _issues(report), _questions(report)
    lines.append(f"Attention: {len(issues)} active issues; {len(questions)} unanswered questions")
    for item in issues[:4]:
        lines.append("  " + _text(item.get("issue_id", "issue")) + ": " + _text(item.get("message")) + " | next: " + _text(item.get("next_action", "Agent review pending")))
    if len(issues) > 4:
        lines.append(f"  {len(issues)-4} additional issues in PROGRESS.md")
    lines.extend("  Question: " + question for question in questions)
    lines += ["Measurements: " + _measurements(report), "Capacity: " + _capacity(report), _secondary(report)]
    return "\n".join(lines)
