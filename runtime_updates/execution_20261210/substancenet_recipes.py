"""Build finite, source-specific execution plans from the current snapshot.

Planning is local. It does not contact publishers, use a model, or alter source
selection. The adapters use previously approved collection routes and preserve
all native scope dimensions. Scientific or unimplemented routes appear in gaps.
"""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import re
import sys

RECIPE_REVISION = "2026-12-deterministic-1"
WONDER_MONTHLY_REVISION = "2026-12-wonder-monthly-markers-2"
RELEASE_PUBLICATION_REVISION = "release-api-4"
FBI_CONTEXT_REVISION = "fbi-context-3"
ACS_NESTED_ARCHIVE_REVISION = "acs-nested-2"
SNAPSHOT = "first-2025-12"
LEHD_NAME = re.compile(r"([a-z]{2})_od_(aux|main)_(JT0[0-5])_([0-9]{4})\.csv\.gz")


def _read(path, fallback=None):
    return json.loads(path.read_text()) if path.exists() else fallback


def apply_collection_revisions(tasks):
    """Reopen corrected preparation tasks; registration follows its dependencies."""
    publication_actions = {"source_pipeline.py": {"fbi", "lehd"},
                           "acs_pipeline.py": {"prepare"}, "cms_fcc_pipeline.py": {"cms", "fcc"},
                           "fcc_paged_pipeline.py": {"run", "finalize"}}
    for task in tasks:
        arguments = task.get("argv", [])
        for index, argument in enumerate(arguments[:-1]):
            script, action = Path(argument).name, arguments[index + 1]
            if action not in publication_actions.get(script, set()):
                continue
            revisions = task["revision"].split("+")
            if RELEASE_PUBLICATION_REVISION not in revisions:
                revisions.append(RELEASE_PUBLICATION_REVISION)
            if script == "source_pipeline.py" and action == "fbi" and FBI_CONTEXT_REVISION not in revisions:
                revisions.append(FBI_CONTEXT_REVISION)
            if script == "acs_pipeline.py" and "--year" in arguments:
                year = arguments[arguments.index("--year") + 1]
                if year in {"2017", "2018", "2019", "2020"} and ACS_NESTED_ARCHIVE_REVISION not in revisions:
                    revisions.append(ACS_NESTED_ARCHIVE_REVISION)
            task["revision"] = "+".join(revisions)
            break


def recovery_index(repository, work_root):
    """Read prior receipts once so completed private source downloads are reused."""
    inventory = repository / "collection_records/fbi-crime/selector-inventory/inventory.json"
    inventory_sha256 = hashlib.sha256(inventory.read_bytes()).hexdigest() if inventory.exists() else None
    results = {}
    roots = {Path(work_root).resolve(), Path("/mnt/substancenet_data/production-jobs")}
    for root in roots:
        if not root.exists():
            continue
        for receipt in root.rglob("batch.json"):
            try:
                batch = _read(receipt)
                if inventory_sha256 is None or batch.get("inventory_sha256") != inventory_sha256:
                    continue
                for entry in batch.get("staged_not_published", []):
                    path = receipt.parent / entry["path"]
                    if not path.is_file() or path.stat().st_size != entry["size_bytes"]:
                        continue
                    key = entry["object_key"]
                    if key in results and results[key]["entry"]["sha256"] != entry["sha256"]:
                        results[key]["conflicting_saved_versions"] = True
                    else:
                        results[key] = dict(entry=entry, acquisition=str(receipt.parent.resolve()))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        for receipt in root.glob("**/reports/first-2025-12/*-20[0-9][0-9].json"):
            try:
                records = _read(receipt)
                workspace = receipt.parents[2]
                for entry in records:
                    name = entry["file_name"]
                    match = LEHD_NAME.fullmatch(name)
                    if not match:
                        continue
                    path = workspace / "staging/first-2025-12/originals" / match.group(4) / name
                    if path.is_file() and path.stat().st_size == entry["file_bytes"]:
                        key = "lehd:" + name
                        if key in results and results[key]["entry"]["sha256"] != entry["sha256"]:
                            results[key]["conflicting_saved_versions"] = True
                        else:
                            results[key] = dict(entry=entry, original=str(path.resolve()))
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return results


def summarize_sources(repository, snapshot=SNAPSHOT):
    """Report actual registration/usable output counts without data rescans.

    These findings close the known finite inventory only. They never declare an
    unknown inventory exhausted or label unavailable publisher years as observed.
    """
    repository = Path(repository)
    root = repository / "snapshots" / snapshot
    summaries = {}
    plan = _read(repository / "collection_records/wonder/job-plan.json", {})
    manifest = _read(root / "row_09/manifest.json", {"files": {}})
    if plan.get("jobs"):
        expected = {job["job_id"] + ".tsv" for job in plan["jobs"]}
        acquired = expected & manifest["files"].keys()
        missing = sorted(expected - acquired)
        summaries[9] = dict(state="In progress" if missing else "Complete with limitations",
                            originals_registered=len(acquired), originals_expected=len(expected),
                            originals_remaining=len(missing), missing_originals=missing,
                            detail="Approved annual and monthly county exports. Source zeros and suppression retained; 2025 provisional. Existing TSV originals are directly usable.")
    fbi = _read(repository / "collection_records/fbi-crime/selector-inventory/inventory.json", {})
    manifest = _read(root / "row_46/manifest.json", {"files": {}, "external_originals": {}})
    if fbi.get("in_period_choices"):
        originals = set(manifest.get("files", {})) | set(manifest.get("external_originals", {}))
        expected = {item["original_filename"] for item in fbi["in_period_choices"]}
        incidents = {item["original_filename"] for item in fbi["in_period_choices"]
                     if item.get("product") == "jurisdiction_nibrs_incident_archive"}
        parsed = {name for name in incidents if any(key.startswith(Path(name).stem + "/") and
                  (key.endswith(".parquet") or key.endswith("/suspected-drugs.csv"))
                  for key in manifest.get("files", {}))}
        summaries[46] = dict(state="In progress" if expected - originals or incidents - parsed else "Complete with limitations",
                            originals_registered=len(expected & originals), originals_expected=len(expected),
                            originals_remaining=len(expected - originals),
                            incident_archives_parsed=len(parsed), incident_archives_expected=len(incidents),
                            incident_archives_remaining=len(incidents - parsed),
                            detail="All selected national arrest and incident archives. Drug observations retain agency geography and native quantity units; agencies are not assumed to be counties.")
    inventories = list((repository / "access_test/row_56").glob("research_*/lodes8-od-inventory.csv"))
    if len(inventories) == 1:
        with inventories[0].open(newline="") as stream:
            entries = list(csv.DictReader(stream))
        manifest = _read(root / "row_56/manifest.json", {"files": {}, "external_originals": {}})
        expected = {entry["filename"] for entry in entries}
        originals = set(manifest.get("external_originals", {}))
        tables = {f"county-flows/{entry['year']}-{entry['job_type']}.parquet" for entry in entries}
        present = tables & manifest.get("files", {}).keys()
        summaries[56] = dict(state="In progress" if expected - originals or tables - present else "Complete with limitations",
                            originals_registered=len(expected & originals), originals_expected=len(expected),
                            originals_remaining=len(expected - originals), county_tables_registered=len(present),
                            county_tables_expected=len(tables), county_tables_remaining=len(tables - present),
                            detail="All inventoried job types and main/aux originals retained. County prefixes preserve source block geography; overlapping job types are separate. Coverage ends at the latest inventoried year.")
    return summaries


def build_plan(repository, work_root, runtime_directory, snapshot=SNAPSHOT,
               python_executable=None):
    """Return concrete command tasks plus explicit implementation gaps.

    `runtime_directory` is the installed update directory, not ledger storage.
    Calling this function again adds newly registered inputs without rebuilding
    already completed derivatives. Task IDs remain stable within the snapshot.
    """
    repository = Path(repository).resolve()
    runtime_directory = Path(runtime_directory).resolve()
    workspace = Path(work_root).resolve() / "source-workflows" / snapshot
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / "recovery-index.json").write_text(json.dumps(recovery_index(repository, work_root), indent=2) + "\n")
    interpreter = str(python_executable or Path.home() / "substancenet-parquet/bin/python")
    adapter = str(runtime_directory / "adapters/source_pipeline.py")
    tasks, gaps, publications = [], [], {}

    def task(identifier, description, action, extra=(), *, dependencies=(), resources=(),
             writes=False, timeout=7200, reserve=100_000_000, revision=RECIPE_REVISION):
        directory = workspace / identifier
        directory.mkdir(parents=True, exist_ok=True)
        item = dict(id=identifier, description=description,
                    argv=[interpreter, "-B", adapter, action, "--repo", str(repository),
                          "--snapshot", snapshot, "--workspace", str(directory), *map(str, extra)],
                    cwd=str(directory), dependencies=list(dependencies), resources=list(resources),
                    writes_checkout=writes, timeout_seconds=timeout, resumable=True,
                    reserve_bytes=reserve, revision=revision,
                    outputs=["complete.json"])
        tasks.append(item)
        return directory

    def integrate(identifier, row, candidate, dependencies):
        task(identifier, f"Register {row} completed collection batch", "integrate",
             ["--candidate", candidate], dependencies=dependencies,
             resources=["snapshot-manifest"], writes=True, timeout=1800)
        publications[identifier] = [f"snapshots/{snapshot}/{row}", f"snapshots/{snapshot}/manifest.json"]

    # The existing monthly originals carry all approved source and query metadata.
    wonder = repository / "snapshots" / snapshot / "row_09"
    wonder_manifest = _read(wonder / "manifest.json", {"files": {}})
    yearly = {}
    for name in sorted(wonder_manifest["files"]):
        match = re.fullmatch(r"D176-(20[0-9]{2})-.+-monthly-[0-9]+\.tsv", name)
        if match and f"monthly-tables/{Path(name).stem}.parquet" not in wonder_manifest["files"]:
            yearly.setdefault(match[1], []).append(name)
    for year, names in sorted(yearly.items()):
        identifier = f"wonder-monthly-{year}"
        directory = task(identifier, f"Parse {len(names)} remaining WONDER monthly exports for {year}",
                         "wonder", ["--year", year], resources=[f"wonder-parser-{year}"],
                         timeout=7200, reserve=500_000_000, revision=WONDER_MONTHLY_REVISION)
        integrate(identifier + "-register", "row_09", directory / "package", [identifier])
    wonder_plan = _read(repository / "collection_records/wonder/job-plan.json", {})
    jobs = wonder_plan.get("jobs", []) if isinstance(wonder_plan, dict) else []
    pending = [job for job in jobs if job.get("database") == "D77" and
               job["job_id"] + ".tsv" not in wonder_manifest["files"]]
    if pending:
        from adapters.wonder_d77_pipeline import build_tasks as wonder_tasks
        additional = wonder_tasks(repository, snapshot, Path(work_root), runtime_directory, pending)
        tasks.extend(additional["tasks"])
        publications.update(additional["publication_paths"])
        gaps.extend(additional["gaps"])

    # FBI: the approved selector inventory is finite; preserve all selected states/years.
    inventory_path = repository / "collection_records/fbi-crime/selector-inventory/inventory.json"
    fbi_manifest = _read(repository / "snapshots" / snapshot / "row_46/manifest.json", {"files": {}})
    if inventory_path.exists():
        inventory = _read(inventory_path)["in_period_choices"]
        for item in inventory:
            if item.get("product") != "jurisdiction_nibrs_incident_archive":
                continue
            name = item["original_filename"]
            original_registered = name in fbi_manifest.get("files", {}) or name in fbi_manifest.get("external_originals", {})
            stem = Path(name).stem
            derivative_registered = any(key.startswith(stem + "/") and
                                        (key.endswith(".parquet") or key.endswith("/suspected-drugs.csv"))
                                        for key in fbi_manifest.get("files", {}))
            if original_registered and derivative_registered:
                continue
            identifier = "fbi-" + stem.lower()
            directory = task(identifier, f"Collect and extract FBI drug observations: {stem}", "fbi",
                             ["--object-key", item["object_key"]], resources=["host:fbi"],
                             timeout=14400, reserve=3_000_000_000)
            integrate(identifier + "-register", "row_46", directory / "package", [identifier])

    # LEHD: a complete year is one finite source workflow. All job types remain separate.
    lehd_manifest = _read(repository / "snapshots" / snapshot / "row_56/manifest.json", {"files": {}, "external_originals": {}})
    inventories = list((repository / "access_test/row_56").glob("research_*/lodes8-od-inventory.csv"))
    if len(inventories) == 1:
        with inventories[0].open(newline="") as stream:
            inventory = list(csv.DictReader(stream))
        grouped = {}
        for item in inventory:
            name = item["filename"]
            if not LEHD_NAME.fullmatch(name):
                raise ValueError("Unexpected filename in approved LEHD inventory")
            grouped.setdefault(item["year"], []).append(item)
        for year, assets in sorted(grouped.items()):
            pending_originals = [a for a in assets if a["filename"] not in lehd_manifest.get("external_originals", {})]
            finished_counties = all(f"county-flows/{year}-{job}.parquet" in lehd_manifest["files"]
                                   for job in sorted({a["job_type"] for a in assets}))
            if not pending_originals and finished_counties:
                continue
            identifier = f"lehd-{year}"
            directory = task(identifier, f"Finish {year} LEHD originals and aggregate county flows", "lehd",
                             ["--year", year], resources=["host:census-lehd", "lehd-staging"],
                             timeout=86400, reserve=sum(int(a["bytes"]) for a in pending_originals) + 2_000_000_000)
            integrate(identifier + "-register", "row_56", directory / "package", [identifier])

    from adapters.acs_pipeline import build_tasks as acs_tasks
    additional = acs_tasks(repository, snapshot, Path(work_root), runtime_directory)
    tasks.extend(additional["tasks"])
    publications.update(additional["publication_paths"])
    for gap in additional.get("gaps", []):
        gaps.append(gap if isinstance(gap, dict) else dict(id="acs-coverage-" + hashlib.sha256(gap.encode()).hexdigest()[:12],
                                                        row=47, kind="limitation", task=gap, reason=gap))
    try:
        from adapters.cms_fcc_pipeline import build_tasks
    except ImportError:
        gaps.append(dict(id="cms-fcc-adapters", rows=[29, 50], task="Install the packaged CMS and FCC adapters"))
    else:
        additional = build_tasks(repository, snapshot, Path(work_root), runtime_directory)
        tasks.extend(additional["tasks"])
        publications.update(additional.get("publication_paths", {}))
        for gap in additional.get("gaps", []):
            if isinstance(gap, dict):
                gaps.append(gap)
            else:
                gaps.append(dict(id="recorded-source-gap-" + hashlib.sha256(gap.encode()).hexdigest()[:12],
                                 row=29 if gap.startswith("CMS") else 50,
                                 task=gap, reason="Recorded coverage or access limitation; no repeated broad investigation",
                                 kind="limitation"))
    apply_collection_revisions(tasks)
    return dict(version=1, id=f"collection-{snapshot}", description="Finite approved source collection and processing",
                tasks=tasks, publication_paths=publications, gaps=gaps,
                metadata=dict(recipe_revision=RECIPE_REVISION, snapshot=snapshot,
                              source_selection="Existing approved inventories; no source removal"))
