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
    26: ("Excluded from first version", "collection_records/nppes/nber-screen/README.md",
         "No historical monthly payload with established applicable reuse terms is available in this snapshot. Excluded from the first usable dataset under the owner's final collection instruction. This does not claim that NPPES does not exist or waive NBER terms."),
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
    if 27 in rows and rows[27][2] not in {"Complete", "Complete with limitations", "Excluded from first version"}:
        gaps.append({"id": "row27-final-targets", "row": 27, "kind": "implementation",
                     "task": "Build a finite last-pass workflow for the remaining already-enumerated HRSA shortage-area targets and dated 2025 leads. Reuse the four verified PDFs; do not re-download them. Retrieve remaining working public originals, retain actual observation dates, and close with documented limitations for unresolved targets. No new open-ended search.",
                     "evidence": "collection_records/hrsa-shortage-areas"})
    return gaps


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
    exclusion_authorized = "sources that remain inaccessible may be excluded from the first usable dataset" in section
    changes, notes = {}, {}
    if closure_authorized:
        for row, (state, evidence, detail) in HISTORICAL_CLOSEOUT.items():
            if row not in rows or rows[row][2] not in {"In progress", "Blocked"}:
                continue
            evidence = evidence.format(snapshot=snapshot)
            evidence_path = repository / evidence
            if not evidence_path.is_file() or not evidence_path.stat().st_size or (row == 26 and not exclusion_authorized):
                continue
            if row != 26 and evidence.endswith("manifest.json"):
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
    lines = path.read_text().splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^\|\s*(\d+)\s*\|", line)
        if not match or int(match[1]) not in changes:
            continue
        row = int(match[1])
        cells = rows[row]
        state, detail = changes[row]
        cells[2], cells[4], cells[5] = state, detail.replace("|", "/"), "None for this version" if state in {"Complete", "Complete with limitations", "Excluded from first version"} else "Agent: execute remaining finite tasks"
        lines[index] = "| " + " | ".join(cells) + " |"
    path.write_text("\n".join(lines) + "\n")
    remaining = [row for row, cells in read_progress(repository).items() if cells[2] not in {"Complete", "Complete with limitations", "Excluded from first version", "Out"}]
    directory = repository / "collection_records/execution"
    directory.mkdir(parents=True, exist_ok=True)
    atomic_json(directory / "collection-closeout.json", {"updated_utc": utc_now(), "snapshot": snapshot,
                "collection_closed": not remaining, "remaining_rows": remaining, "counts": counts(repository), "sources": notes,
                "construction": "May proceed with available data under the final collection instruction. Scientific construction choices remain explicit parameters."})
    if logger:
        logger("collection_progress", message=f"{len(remaining)} sources still have executable or unresolved collection work. Counts come from source inventories, not model work units.")
    return ["collection_records/PROGRESS.md", "collection_records/execution/collection-closeout.json"]
