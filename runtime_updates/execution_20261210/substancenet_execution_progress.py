"""Update collection progress from receipts without revalidating the dataset."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import json
import re

from substancenet_execution_state import atomic_json, utc_now


# These findings already exist in the repository. The owner explicitly ended
# open-ended recovery searches; no new assertion of publisher nonexistence is made.
HISTORICAL_CLOSEOUT = {
    10: ("Complete with limitations", "collection_records/cdc-county-overdose/historical-recovery/q042/Q042_HANDOFF.md",
         "Retain the collected county series. January 2017–December 2019 ending months remain unavailable on the tested recovery routes. Closed for this version under the owner's final collection instruction; no new search or coverage claim."),
    28: ("Complete with limitations", "snapshots/{snapshot}/row_28/manifest.json",
         "Use the verified point-in-time inventories for 2021–2025. Do not infer intervening dates or 2017–2020 observations. Earlier unverified leads are deferred from this version; collected files are retained."),
    43: ("Complete with limitations", "snapshots/{snapshot}/row_43/manifest.json",
         "Use the dated pooled windows already registered. The 2015–2019 and 2017–2021 windows remain unavailable on tested routes. The separate undated eGIS features are not assigned a pooled period."),
    45: ("Complete with limitations", "snapshots/{snapshot}/row_45/manifest.json",
         "Use the collected national annual series and verified local observations with their geography caveats. Post-2018 local series are not nationwide county estimates. Open-ended searches for newer products are closed for this version."),
}


def read_progress(repository):
    path = Path(repository) / "collection_records/PROGRESS.md"
    rows = {}
    if not path.exists():
        return rows
    for line in path.read_text().splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 6 and cells[0].isdigit():
            rows[int(cells[0])] = cells
    return rows


def counts(repository):
    values = read_progress(repository)
    return {"selected": len(values), **dict(Counter(cells[2] for cells in values.values()))}


def outstanding_followup(repository):
    rows = read_progress(repository)
    gaps = []
    # Known finite leads deserve one final pass; do not replace that with an
    # indefinite research queue or silently declare inaccessible files collected.
    for row in (26, 27):
        if row in rows and (rows[row][2] not in {"Complete", "Complete with limitations", "Excluded from first version"}
                            or row == 26 and not completion_dispositions(repository).get("26", {}).get("executed")):
            gaps.append({"id": f"row{row}-collection-completion", "row": row, "kind": "collection",
                         "task": "Run substancenet_execution_finish.py for the finite source recovery and registration pass. It preserves all completed work and records source-specific dispositions.",
                         "evidence": "collection_records/execution/completion-20261212/dispositions.json"})
    return gaps


def completion_dispositions(repository, snapshot=None):
    path = Path(repository) / "collection_records/execution/completion-20261212/dispositions.json"
    if not path.is_file():
        return {}
    document = json.loads(path.read_text())
    if document.get("version") != 1 or snapshot is not None and document.get("snapshot") != snapshot:
        return {}
    return document.get("sources", {})


def exclusion_evidence_registered(repository, snapshot, row, result):
    """A URL or nonexistent path is not a completed source recovery record."""
    if not str(result.get("reason", "")).strip():
        return False
    row_directory = Path(repository) / "snapshots" / snapshot / f"row_{row:02d}"
    manifest_path = row_directory / "manifest.json"
    if not manifest_path.is_file():
        return False
    manifest = json.loads(manifest_path.read_text())
    required = result.get("evidence_files")
    if not isinstance(required, list) or not required:
        return False
    for name in required:
        if not isinstance(name, str) or Path(name).is_absolute() or ".." in Path(name).parts:
            return False
        if name not in manifest.get("files", {}) or not (row_directory / name).is_file():
            return False
    if row == 26:
        inventory_name = "collection-finish/inventory.json"
        if inventory_name not in required:
            return False
        inventory = json.loads((row_directory / inventory_name).read_text())
        receipts = inventory.get("evidence", [])
        if not isinstance(receipts, list) or not receipts:
            return False
        if not all(isinstance(item, dict) and item.get("address") and item.get("attempts")
                   and any(attempt.get("status") in {"complete", "failed"} for attempt in item["attempts"])
                   for item in receipts):
            return False
    return True


def refresh_progress(repository, snapshot, logger=None):
    repository = Path(repository)
    path = repository / "collection_records/PROGRESS.md"
    if not path.exists():
        return []
    rows = read_progress(repository)
    owner = repository / "OVERRIDES.md"
    owner_text = owner.read_text() if owner.exists() else ""
    heading = "### Final collection and transition to construction"
    section = owner_text.split(heading, 1)[1].split("\n### ", 1)[0] if heading in owner_text else ""
    section = re.sub(r"\s+", " ", section).lower()
    closure_authorized = all(instruction in section for instruction in (
        "stop open-ended investigations of unavailable historical products",
        "document unresolved coverage limitations and close those collections",
    ))
    changes, notes = {}, {}
    if closure_authorized:
        for row, (state, evidence, detail) in HISTORICAL_CLOSEOUT.items():
            if row not in rows or rows[row][2] not in {"In progress", "Blocked"}:
                continue
            evidence = evidence.format(snapshot=snapshot)
            evidence_path = repository / evidence
            if not evidence_path.is_file() or not evidence_path.stat().st_size:
                continue
            if evidence.endswith("manifest.json"):
                document = json.loads((repository / evidence).read_text())
                if not document.get("files") and not document.get("external_originals"):
                    continue
            if row == 10:
                manifest_path = repository / "snapshots" / snapshot / "row_10/manifest.json"
                if not manifest_path.is_file():
                    continue
                document = json.loads(manifest_path.read_text())
                if not document.get("files") and not document.get("external_originals"):
                    continue
            changes[row] = (state, detail)
            notes[row] = {"state": state, "evidence": evidence, "reason": detail}
    try:
        from substancenet_recipes import summarize_sources
    except ImportError:
        summarize_sources = None
    if summarize_sources:
        for row, result in summarize_sources(repository, snapshot).items():
            if row not in rows:
                continue
            state = result.get("state", "In progress")
            if state in {"Complete", "Complete with limitations"} and result.get("originals_expected") == 0:
                state = "In progress"
                result = {**result, "state": state, "detail": "The saved inventory is empty; no collection-completion claim is supported."}
            detail = result.get("detail") or result.get("reason") or json.dumps({key: value for key, value in result.items() if key not in {"state", "missing_originals"}}, sort_keys=True)
            changes[row] = (state, detail)
            notes[row] = result
    # CMS/FCC routines return only pending known native originals plus explicit holds.
    try:
        from adapters.cms_fcc_pipeline import cms_inventory, fcc_inventory
        for row, inspect in ((29, cms_inventory), (50, fcc_inventory)):
            if row not in rows:
                continue
            pending, gaps, inventory_path = inspect(repository, snapshot)
            manifest = repository / "snapshots" / snapshot / f"row_{row:02d}/manifest.json"
            if inventory_path and manifest.exists():
                registered = json.loads(manifest.read_text())
                has_originals = bool(registered.get("external_originals")) or any(str(name).lower().endswith((".csv", ".csv.gz", ".zip", ".tsv")) for name in registered.get("files", {}))
                state = "In progress" if pending or not has_originals else "Complete with limitations" if gaps else "Complete"
                detail = (f"{len(pending)} unregistered approved native originals remain in the saved inventory. Native originals can be read directly; redundant reconstruction is not required. "
                          if row == 29 else f"{len(pending)} unregistered approved historical FCC editions remain in the saved inventory. "
                          "Registered coverage may use completed native exports or complete publisher API page sets, recorded separately in source metadata. ")
                detail += " ".join(str(gap) for gap in gaps)
                changes[row] = (state, detail)
                notes[row] = {"state": state, "remaining": len(pending), "limitations": gaps}
    except (ImportError, FileNotFoundError):
        pass
    try:
        from adapters.acs_pipeline import summarize_acs
        result = summarize_acs(repository, snapshot)
        if 47 in rows and result:
            changes[47] = (result["state"], result["detail"])
            notes[47] = result
    except (ImportError, FileNotFoundError):
        pass
    dispositions = completion_dispositions(repository, snapshot)
    if 26 in rows and rows[26][2] == "Excluded from first version" and not dispositions.get("26", {}).get("executed"):
        changes[26] = ("In progress", "The earlier blanket exclusion is superseded. A finite historical NPPES recovery pass must record actual access or suitability evidence before closure.")
        notes[26] = {"state": "In progress", "reason": changes[26][1]}
    for number, result in dispositions.items():
        if not number.isdecimal() or int(number) not in rows or not isinstance(result, dict):
            continue
        row = int(number)
        state = result.get("state", "In progress")
        if state not in {"Complete", "Complete with limitations", "Excluded from first version", "In progress", "Blocked"}:
            continue
        terminal = state in {"Complete", "Complete with limitations", "Excluded from first version"}
        reason = str(result.get("reason") or "Source disposition is awaiting execution.")
        if terminal and not result.get("executed"):
            state, reason = "In progress", "The collection completion pass has not executed this source."
        if state == "Excluded from first version" and not exclusion_evidence_registered(repository, snapshot, row, result):
            state, reason = "Blocked", "An exclusion needs registered source-specific access or suitability evidence and an explicit reason."
        if state in {"Complete", "Complete with limitations"}:
            manifest_path = repository / "snapshots" / snapshot / f"row_{row:02d}/manifest.json"
            manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
            if not manifest.get("files") and not manifest.get("external_originals"):
                state, reason = "Blocked", "Collection completion has no registered snapshot outputs."
        changes[row] = (state, reason)
        notes[row] = {**result, "state": state, "reason": reason}
    lines = path.read_text().splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^\|\s*(\d+)\s*\|", line)
        if not match or int(match[1]) not in changes:
            continue
        row = int(match[1])
        cells = rows[row]
        state, detail = changes[row]
        cells[2], cells[4], cells[5] = state, detail.replace("|", "/"), "None for this version" if state in {"Complete", "Complete with limitations", "Excluded from first version"} else "Agent: execute remaining finite tasks"
        manifest = repository / "snapshots" / snapshot / f"row_{row:02d}/manifest.json"
        if cells[3] == "No snapshot files" and manifest.is_file():
            cells[3] = f"[Snapshot manifest](../snapshots/{snapshot}/row_{row:02d}/manifest.json)"
        lines[index] = "| " + " | ".join(cells) + " |"
    path.write_text("\n".join(lines) + "\n")
    remaining = [row for row, cells in read_progress(repository).items() if cells[2] not in {"Complete", "Complete with limitations", "Excluded from first version", "Out"}]
    directory = repository / "collection_records/execution"
    directory.mkdir(parents=True, exist_ok=True)
    atomic_json(directory / "collection-closeout.json", {"updated_utc": utc_now(), "snapshot": snapshot,
                "collection_closed": not remaining, "remaining_rows": remaining, "counts": counts(repository), "sources": notes,
                "construction": "Collection dispositions are closed; the census may proceed." if not remaining else "Finish the remaining source resolutions before starting the census."})
    if logger:
        logger("collection_progress", message=f"{len(remaining)} sources still have executable or unresolved collection work. Counts come from source inventories, not model work units.")
    return ["collection_records/PROGRESS.md", "collection_records/execution/collection-closeout.json"]
