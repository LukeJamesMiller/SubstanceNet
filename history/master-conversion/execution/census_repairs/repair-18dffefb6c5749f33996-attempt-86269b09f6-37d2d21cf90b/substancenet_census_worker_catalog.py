"""Prepared, independently resumable census catalog jobs and final assembly."""
from __future__ import annotations

from collections.abc import Mapping
import hashlib
import json
from pathlib import Path
import time

import substancenet_census_analysis as a
from substancenet_census_storage import (
    DiskMapping, ReceiptOverlay, materialize, read_source_receipt, stream_json,
    write_source_receipt,
)

VERSION = "2026-12-catalog-tasks-1"
METADATA = ("sources", "products", "assets", "tables", "schemas", "fields", "relationships", "key_domains", "unassigned_production", "metadata_issues")
EARLY = (*METADATA, "objects", "locations", "contributions", "coverage_comparisons", "dispositions")
LATE = ("measurements", "issues", "representation_estimates", "decisions")


def _json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


def _workspace(output, context):
    supplied = context.get("_analysis_workspace")
    probes = (context.get("probe_configuration") or {}).get("temporary_directory")
    root = Path(supplied) if supplied else Path(probes).parent / "analysis-v12" if probes else Path(output).parent / ".census-analysis-v12"
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def _source_inputs(records, workspace):
    """Freeze small input handles, never copy an immutable source catalog."""
    paths, proof = [], []
    for record in records:
        base = record.base if isinstance(record, ReceiptOverlay) else record
        if isinstance(base, DiskMapping) and base.store.readonly:
            stat = base.store.path.stat()
            reference = {"version": 1, "catalog_file": str(base.store.path), "record_node": base.node_id,
                         "record_path": list(base._path), "collection_counts": {key: len(value) for key, value in base.items() if isinstance(value, a.Sequence) and not isinstance(value, str)}}
            fingerprint = a._identity("source-input", [reference, stat.st_size, stat.st_mtime_ns,
                materialize(record.overrides) if isinstance(record, ReceiptOverlay) else None])
            document = {"_census_storage": reference}
            dependencies = [{"version": 1, "catalog_file": str(item)} for item in sorted(base.store.dependencies())]
            if dependencies:
                document["_census_catalog_dependencies"] = dependencies
            if isinstance(record, ReceiptOverlay):
                document["_census_record_overrides"] = materialize(record.overrides)
            path = workspace / "inputs" / (fingerprint + ".json")
            if not path.is_file():
                stream_json(path, document)
        else:
            fingerprint = a._identity("source-input", record)
            path = workspace / "inputs" / (fingerprint + ".json")
            if not path.is_file():
                saved = write_source_receipt(path, {"input_signature": fingerprint}, record)
                saved.close()
        paths.append(str(path))
        proof.append([int(record["row"]), fingerprint])
    return paths, a._identity("source-set", proof)


def _records(seed):
    return [read_source_receipt(path)["record"] for path in seed["source_receipts"]]


def _close(records):
    for record in records:
        if hasattr(record, "close"):
            record.close()


def _save_seed(path, seed):
    saved = write_source_receipt(path, {"input_signature": seed["input_signature"], "phase": seed["phase"]}, seed)
    saved.close()


def _load_seed(context):
    path = Path(context["_analysis_seed_path"])
    return path, read_source_receipt(path)["record"]


def _job_stage(name):
    return "C" if name in METADATA else "D" if name in {"contributions", "coverage_comparisons"} else "E" if name in {"objects", "locations", "measurements", "representation_estimates"} else "F"


def _file_valid(repository, metadata, *, legacy=False):
    path = Path(repository) / metadata["path"]
    if not path.is_file() or path.stat().st_size != metadata.get("bytes", metadata.get("size_bytes")):
        return False
    observed = a._file_metadata(path, metadata.get("sha256"))
    if not legacy and metadata.get("sha256") and metadata.get("_file_stat") == observed["_file_stat"]:
        return True
    digest, count = hashlib.sha256(), 0
    with path.open("rb") as stream:
        if legacy:
            for line in stream:
                digest.update(line)
                if line.strip():
                    json.loads(line)
                    count += 1
        else:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    if legacy and count != metadata.get("records"):
        return False
    if metadata.get("sha256") and metadata["sha256"] != digest.hexdigest():
        return False
    metadata.update(a._file_metadata(path, digest.hexdigest()))
    return True


def _valid_result(job):
    result = _json(job["result_path"])
    if not result or result.get("state") != "complete" or result.get("input_signature") != job["input_signature"]:
        return None
    try:
        if not all(_file_valid(job["repository"], item) for item in (*result["catalog"]["shards"], *result["catalog"].get("fragment_shards", []))):
            return None
    except (OSError, ValueError, KeyError):
        return None
    return result


def _import_metadata(job, seed):
    if job["name"] not in METADATA:
        return None
    old = _json(Path(seed["output_directory"]) / "METADATA_MANIFEST.json")
    proof = seed["run_context"].get("source_receipt_revisions")
    if not old or not proof or old.get("input", {}).get("source_receipt_revisions") != materialize(proof):
        return None
    component = next((item for item in old.get("catalogs", []) if item.get("name") == job["name"]), None)
    if component is None:
        return None
    try:
        for item in (*component["shards"], *component.get("fragment_shards", [])):
            if not _file_valid(job["repository"], item, legacy=True):
                return None
    except (OSError, ValueError, KeyError):
        return None
    return {"state": "complete", "input_signature": job["input_signature"], "catalog": component,
            "completed_utc": a._now(), "reused_metadata_checkpoint": True,
            "validation": "Matching immutable source receipt revisions; legacy output sizes, JSON record counts and new SHA-256 receipts verified once"}


def _prepare_jobs(seed_path, seed, names):
    workspace = Path(seed["workspace"])
    manifest_path = workspace / (seed["input_signature"] + "-catalog-jobs.json")
    manifest = _json(manifest_path, {"version": VERSION, "tasks": []})
    by_name = {item["name"]: item for item in manifest["tasks"]}
    counts = seed["source_counts"]
    totals = {"sources": counts["sources"], "assets": counts["assets"], "tables": counts["tables"], "fields": counts["fields"],
              "objects": len(seed["objects"]), "contributions": len(seed["contributions"]), "relationships": len(seed["relationships"])}
    for name in names:
        dependency = seed["source_signature"] if name in METADATA or name in {"objects", "locations", "dispositions"} else seed["input_signature"]
        if name in LATE:
            dependency = [dependency, seed.get("measurement_result_signature")]
        signature = a._identity("catalog-input", [VERSION, name, dependency])
        job_path = workspace / "jobs" / f"{name}-{signature}.json"
        result_path = workspace / "catalog-receipts" / f"{name}-{signature}.json"
        job = {"version": VERSION, "work_id": "catalog:" + name, "name": name, "input_signature": signature,
               "stage": _job_stage(name), "operation": "write " + name + " catalog", "seed_path": str(seed_path),
               "repository": seed["repository"], "output_directory": seed["output_directory"],
               "directory": str(Path(seed["output_directory"]) / "catalog" / (name + "-" + signature.rsplit("-", 1)[-1])),
               "job_path": str(job_path), "result_path": str(result_path), "total": totals.get(name),
               "module": "substancenet_census_worker_catalog", "function": "execute_task",
               "memory_estimate_bytes": 384 * 1024 ** 2}
        result = _valid_result(job) or _import_metadata(job, seed)
        if result:
            stream_json(result_path, result)
        job["state"] = "complete" if result else "pending"
        stream_json(job_path, job)
        by_name[name] = {**job, "task_argument": {"job_path": str(job_path)}, "reused": bool(result)}
    manifest.update(seed_path=str(seed_path), input_signature=seed["input_signature"],
                    tasks=[by_name[name] for name in (*EARLY, *LATE) if name in by_name])
    stream_json(manifest_path, manifest)
    return str(manifest_path), manifest["tasks"]


def _manifest_result(seed_path, seed, measurement_manifest, catalog_manifest, tasks):
    return {"state": "prepared", "seed_path": str(seed_path), "input_signature": seed["input_signature"],
            "measurement_manifest_path": measurement_manifest["manifest_path"], "measurement_tasks": measurement_manifest["groups"],
            "catalog_manifest_path": catalog_manifest, "catalog_tasks": [task for task in tasks if task["name"] in EARLY],
            "planned_catalog_count": len(EARLY) + len(LATE),
            "output_paths": materialize(seed.get("overview_paths", [])), "early_overview_output_paths": materialize(seed.get("overview_paths", [])),
            "counts": materialize(seed["source_counts"])}


def _written_metadata(repository, paths):
    cache = a._workspace().cache.get("output_metadata", {})
    result = []
    for relative in paths:
        path = (Path(repository) / relative).resolve()
        metadata = cache.get(str(path))
        if metadata is None:
            raise RuntimeError("New output is missing its write-time digest: " + str(path))
        result.append({"path": relative, **metadata})
    return result


@a._bounded_working_set
def prepare_analysis(repository, snapshot, source_records, output_directory, run_context, emit=None, cancelled=None):
    from substancenet_census_measurements import prepare_group_jobs
    repository, output = Path(repository).resolve(), Path(output_directory).resolve()
    records = sorted(source_records, key=lambda record: int(record["row"]))
    workspace = _workspace(output, run_context)
    source_receipts, source_signature = _source_inputs(records, workspace)
    baseline, baseline_issues = a._baseline(repository, records, run_context)
    signature = a._identity("analysis-input", [VERSION, source_signature, baseline, run_context.get("probe_configuration", {}), run_context.get("selected_source_rows")])
    seed_path = workspace / (signature + "-seed.json")
    if seed_path.is_file():
        retained = read_source_receipt(seed_path)["record"]
        seed = dict(retained.items())
        seed["run_context"] = {**materialize(retained["run_context"]), **{key: value for key, value in run_context.items() if not key.startswith("_")}}
        overview = a.write_incremental_overview(repository, snapshot, records, output, seed["run_context"], emit, cancelled)
        seed["overview_paths"] = overview["output_paths"]
        seed["overview_metadata"] = _written_metadata(repository, overview["output_paths"])
        a._activity(emit, "Reusing the prepared analysis and completed catalog tasks", stage="C", operation="resume prepared work")
        manifest = prepare_group_jobs(seed["measurement_plan"], run_id=run_context.get("run_id"))
        seed["measurement_manifest_path"] = manifest["manifest_path"]
        _save_seed(seed_path, seed)
        catalog_manifest, tasks = _prepare_jobs(seed_path, seed, EARLY)
        retained.close()
        return _manifest_result(seed_path, seed, manifest, catalog_manifest, tasks)
    rows = [int(record["row"]) for record in records]
    if len(rows) != len(set(rows)):
        raise ValueError("Census source records contain duplicate rows")
    selected = sorted(set(int(row) for row in run_context.get("selected_source_rows", rows)))
    total = int(run_context.get("selected_sources_total", len(selected)))
    missing, unexpected = sorted(set(selected) - set(rows)), sorted(set(rows) - set(selected))
    scope = {"selected_sources_total": total, "selected_source_rows": selected, "supplied_source_rows": rows,
             "supplied_sources_total": len(rows), "missing_source_rows": missing, "unexpected_source_rows": unexpected,
             "coverage_complete": not missing and not unexpected and len(rows) == total}
    context = {key: value for key, value in run_context.items() if not key.startswith("_")}
    context["source_scope"] = scope
    overview = a.write_incremental_overview(repository, snapshot, records, output, context, emit, cancelled)
    context["source_overview"] = _json(output / "OVERVIEW.json")["source_summaries"]
    native, native_issues = a._evidence_coverage(records)
    context["native_evidence_coverage"] = native
    a._activity(emit, "Preparing the shared relationship and storage inputs once", stage="C", operation="prepare analysis", done=0, total=len(records), unit="sources")
    relationships = a.build_relationships(records)
    assets, objects, storage_issues = a._storage_objects(records)
    contributions = a._contributions(records, objects, relationships, baseline, emit, cancelled)
    a._activity(emit, "Planning compatible representation groups", stage="C", operation="representation planning")
    plan = a._representation_plan(records, context)
    a._activity(emit, "Preparing resumable measurement jobs", stage="C", operation="measurement job preparation")
    measurement_manifest = prepare_group_jobs(plan, run_id=run_context.get("run_id"))
    a._activity(emit, "Checking retained catalog references", stage="C", operation="reference checks")
    reference_issues = a._validate_references(records)
    coverage_issues = []
    if not scope["coverage_complete"]:
        coverage_issues.append(a._issue("execution", f"Source coverage is incomplete: {len(rows)}/{total} sources supplied", "Resume the listed unfinished sources", severity="error", code="incomplete_source_coverage", missing_source_rows=missing))
    initial_issues = list(storage_issues) + list(baseline_issues) + list(reference_issues) + coverage_issues + list(native_issues)
    for issue in initial_issues:
        if issue.get("severity") == "error":
            a._activity(emit, issue["message"], event={"kind": "failure", "work_id": "analysis:prepare", "stage": "C", "message": issue["message"], "evidence": materialize(issue.get("evidence", []))}, stage="C")
    counts = {"sources": len(records), "assets": sum(len(record.get("assets", [])) for record in records),
              "tables": sum(len(record.get("tables", [])) for record in records), "fields": sum(item["schema_field_entries"] for item in contributions)}
    seed = {"version": VERSION, "phase": "prepared", "input_signature": signature, "source_signature": source_signature,
            "repository": str(repository), "snapshot": snapshot, "output_directory": str(output), "workspace": str(workspace),
            "source_receipts": source_receipts, "source_counts": counts, "run_context": context,
            "overview_paths": overview["output_paths"], "overview_metadata": _written_metadata(repository, overview["output_paths"]),
            "native_coverage": native, "native_issues": native_issues,
            "relationships": relationships, "assets": assets, "objects": objects, "baseline": baseline,
            "contributions": contributions, "measurement_plan": plan, "measurement_manifest_path": measurement_manifest["manifest_path"],
            "initial_issues": initial_issues, "reference_issues": reference_issues}
    _save_seed(seed_path, seed)
    catalog_manifest, tasks = _prepare_jobs(seed_path, seed, EARLY)
    a._activity(emit, f"Prepared {len(tasks)} catalog tasks and {len(measurement_manifest['groups'])} measurement groups", stage="C", operation="dispatch prepared work", done=0, total=len(tasks), unit="catalogs")
    return _manifest_result(seed_path, seed, measurement_manifest, catalog_manifest, tasks)


def _entries(name, records, seed):
    mapping = {"sources": a._source_summaries, "products": a._products, "assets": a._asset_records,
               "tables": a._table_records, "schemas": a._schema_records, "fields": a._field_records,
               "key_domains": a._recorded_domains, "unassigned_production": a._unassigned_production_records}
    if name in mapping:
        return mapping[name](records)
    if name == "metadata_issues":
        return a._unique_issues(records, seed["native_issues"])
    if name == "locations":
        return a._physical_locations(seed["assets"])
    if name == "coverage_comparisons":
        # These exact comparisons were already computed for contributions.
        # Reuse that durable result instead of traversing every recorded key
        # domain and rebuilding its SQLite set indexes a third time.
        return (comparison for contribution in seed["contributions"]
                for comparison in contribution.get("recorded_key_coverage_effects", []))
    if name == "dispositions":
        return a._cleanup_records(seed["objects"], seed["assets"])
    if name == "representation_estimates":
        return seed["allowance"].get("predictions", [])
    return seed[name]


@a._bounded_working_set
def execute_task(task, emit=None, cancelled=None):
    job = _json(task["job_path"])
    if not job:
        raise ValueError("Catalog task descriptor is missing")
    existing = _valid_result(job)
    if existing:
        if emit:
            emit("Reusing completed " + job["name"] + " catalog", event={"kind": "completed", "work_id": job["work_id"], "input_signature": job["input_signature"], "stage": job["stage"], "reused": True}, stage=job["stage"], done=existing["catalog"]["records"], total=existing["catalog"]["records"], unit="records")
        return {**existing, "result_path": job["result_path"], "reused": True}
    seed, records = None, []
    def progress(message, **details):
        if emit:
            emit(message, event={"kind": "progress", "work_id": job["work_id"], "input_signature": job["input_signature"], "stage": job["stage"], **details}, **details)
    try:
        stream_json(job["result_path"], {"state": "running", "input_signature": job["input_signature"], "started_utc": a._now()})
        seed = read_source_receipt(job["seed_path"])["record"]
        records = _records(seed) if job["name"] in METADATA else []
        catalog = a._catalog(Path(job["repository"]), Path(job["directory"]), job["name"], _entries(job["name"], records, seed),
                             cancelled, progress, job.get("total"), job["stage"])
        result = {"state": "complete", "work_id": job["work_id"], "input_signature": job["input_signature"],
                  "catalog": catalog, "completed_utc": a._now(), "result_path": job["result_path"]}
        stream_json(job["result_path"], result)
        if emit:
            emit("Completed " + job["name"] + " catalog", event={"kind": "completed", "work_id": job["work_id"], "input_signature": job["input_signature"], "stage": job["stage"], "done": catalog["records"], "total": catalog["records"]}, stage=job["stage"], done=catalog["records"], total=catalog["records"], unit="records")
        return result
    except Exception as error:
        failure = {"state": "failed", "work_id": job["work_id"], "input_signature": job["input_signature"], "stage": job["stage"],
                   "message": a._redact_text(f"{type(error).__name__}: {error}"), "evidence": [job["job_path"], job["result_path"]], "failed_utc": a._now()}
        stream_json(job["result_path"], failure)
        if emit:
            emit(failure["message"], event={"kind": "failure", **failure}, stage=job["stage"])
        raise
    finally:
        _close(records)
        if seed is not None:
            seed.close()


def _catalogs(seed, names):
    manifest = _json(Path(seed["workspace"]) / (seed["input_signature"] + "-catalog-jobs.json"))
    by_name = {task["name"]: task for task in manifest["tasks"]}
    catalogs = []
    for name in names:
        job = by_name.get(name)
        result = _valid_result(job) if job else None
        if not result:
            raise RuntimeError("Catalog task remains unfinished or failed validation: " + name)
        catalogs.append(result["catalog"])
    return catalogs


@a._bounded_working_set
def finalize_metadata_checkpoint(repository, snapshot, source_records, output_directory, run_context, emit=None, cancelled=None):
    _, seed = _load_seed(run_context)
    try:
        catalogs = _catalogs(seed, METADATA)
        output, repository = Path(output_directory), Path(repository)
        public_plan = {key: value for key, value in seed["measurement_plan"].items() if key not in {"groups", "native_retained"}}
        public_plan["groups"] = [{key: value for key, value in group.items() if key not in {"tables", "field_names", "schema_fields"}} for group in seed["measurement_plan"]["groups"]]
        a._atomic_json(output / "MEASUREMENT_PLAN.json", public_plan)
        a._atomic_json(output / "METADATA_MANIFEST.json", {"version": a.VERSION, "snapshot": snapshot, "created_utc": a._now(),
            "input": seed["run_context"], "catalogs": catalogs, "native_evidence_coverage": seed["native_coverage"],
            "measurement_plan": a._relative(repository, output / "MEASUREMENT_PLAN.json")})
        counts = seed["source_counts"]
        text = ["# Census metadata checkpoint", "", f"Snapshot: {snapshot}. Run: {run_context.get('run_id', seed['run_context'].get('run_id', 'unknown'))}.", "",
            f"Sources: {counts['sources']}; artifacts: {counts['assets']:,}; native tables: {counts['tables']:,}; field records: {counts['fields']:,}.", "",
            "All listed catalog tasks have completed and their output receipts validate. Storage measurements and dependent final findings can continue independently.", "",
            "[Metadata catalog manifest](METADATA_MANIFEST.json) · [Current source summary](OVERVIEW.json) · [Live progress](PROGRESS.md)", ""]
        a._atomic_text(output / "METADATA_CHECKPOINT.md", "\n".join(text))
        paths = a._all_paths(catalogs) + [a._relative(repository, output / name) for name in ("MEASUREMENT_PLAN.json", "METADATA_MANIFEST.json", "METADATA_CHECKPOINT.md")]
        stream_json(Path(seed["workspace"]) / (seed["input_signature"] + "-metadata-checkpoint.json"),
                    {"input_signature": seed["input_signature"], "output_metadata": _written_metadata(repository, paths[len(a._all_paths(catalogs)):])})
        a._activity(emit, "Metadata checkpoint complete; independent remaining tasks continue", stage="C", operation="metadata checkpoint complete", done=len(METADATA), total=len(METADATA), unit="catalogs")
        return {"state": "complete" if seed["native_coverage"]["complete"] else "partial", "stage": "C", "catalogs": catalogs, "output_paths": paths, "counts": materialize(counts)}
    finally:
        seed.close()


@a._bounded_working_set
def prepare_catalog_jobs(repository, snapshot, source_records, output_directory, run_context, emit=None, cancelled=None):
    from substancenet_census_measurements import collect_group_results
    seed_path, retained = _load_seed(run_context)
    records = _records(retained)
    try:
        seed = dict(retained.items())
        measurements, allowance, probe_issues = collect_group_results(seed["measurement_plan"], seed["measurement_manifest_path"], a._issue, a._now)
        context = {**materialize(seed["run_context"]), "measurement_scope": allowance}
        storage, locations = a._storage_report(seed["objects"], seed["assets"], measurements, context)
        extra = list(seed["initial_issues"]) + list(probe_issues)
        if storage["retained_native_objects"]["unknown_objects"]:
            extra.append(a._issue("documentation", f"{storage['retained_native_objects']['unknown_objects']} retained object sizes remain unsupported", "Use saved transfer/stat receipts to resolve the named objects", ["objects catalog"]))
        if storage["unclassified_registered_objects"]["objects"]:
            extra.append(a._issue("documentation", f"{storage['unclassified_registered_objects']['objects']} retained objects have unresolved storage roles", "Resolve roles from saved provenance receipts", ["assets catalog"]))
        if storage["unregistered_private_objects"]["asset_records"]:
            extra.append(a._issue("documentation", f"{storage['unregistered_private_objects']['asset_records']} source-assigned private objects are retained without completed publication registration", "Reconcile their authoritative and recovery locations before choosing dispositions", ["assets catalog"]))
        issues = a._unique_issues(records, extra)
        measurement_manifest = _json(seed["measurement_manifest_path"])
        receipt_revisions = []
        for group in measurement_manifest["groups"]:
            path = Path(group["receipt_path"])
            stat = path.stat() if path.is_file() else None
            receipt_revisions.append([str(path), stat.st_size if stat else None, stat.st_mtime_ns if stat else None])
        seed.update(phase="catalogs_prepared", measurements=measurements, allowance=allowance, issues=issues,
                    decisions=a._decision_register(issues), storage=storage,
                    run_context={key: value for key, value in context.items() if key != "measurement_scope"},
                    measurement_result_signature=allowance.get("measurement_result_revision") or a._identity("measurement-results", receipt_revisions))
        _save_seed(seed_path, seed)
        manifest_path, tasks = _prepare_jobs(seed_path, seed, LATE)
        a._activity(emit, "Prepared the remaining measured-result and decision catalogs", stage="F", operation="dispatch final catalogs", done=sum(task["state"] == "complete" for task in tasks), total=len(tasks), unit="catalogs")
        return {"state": "prepared", "seed_path": str(seed_path), "input_signature": seed["input_signature"], "catalog_manifest_path": manifest_path,
                "catalog_tasks": tasks, "measurement_allowance": materialize({key: value for key, value in allowance.items() if key != "predictions"}),
                "counts": materialize(seed["source_counts"])}
    finally:
        _close(records)
        retained.close()


def _storage_with_catalog_bytes(seed, catalog_bytes):
    storage = materialize(seed["storage"])
    native, additive = storage["candidate_representations"]
    native["known_bytes"] += catalog_bytes
    if native["total_bytes"] is not None:
        native["total_bytes"] += catalog_bytes
    native["new_catalog_bytes"] = catalog_bytes
    for key in ("known_total_scenario_low_bytes", "known_total_scenario_high_bytes", "total_scenario_low_bytes", "total_scenario_high_bytes"):
        if additive[key] is not None:
            additive[key] += catalog_bytes
    storage["archival_package"]["catalog_bytes"] = catalog_bytes
    storage["archival_package"]["known_bytes_including_catalog"] += catalog_bytes
    peak = storage["peak_working_space"]
    peak["known_peak_subtotal_bytes"] += catalog_bytes
    if peak["complete_upper_bound"] is not None:
        peak["complete_upper_bound"] += catalog_bytes
    storage["future_snapshot_scenarios"][0]["catalog_bytes_reference"] = catalog_bytes
    return storage


@a._bounded_working_set
def finalize_analysis(repository, snapshot, source_records, output_directory, run_context, emit=None, cancelled=None):
    _, seed = _load_seed(run_context)
    records = _records(seed)
    try:
        if seed.get("phase") != "catalogs_prepared":
            raise RuntimeError("Measured-result catalogs have not been prepared")
        repository, output = Path(repository), Path(output_directory)
        catalogs = _catalogs(seed, (*EARLY, *LATE))
        count_by_name = {item["name"]: item["records"] for item in catalogs}
        a._activity(emit, "Assembling the final report from completed catalog receipts", stage="F", operation="final report assembly",
                    done=len(catalogs), total=len(EARLY) + len(LATE), unit="catalogs")
        catalog_files = [part for component in catalogs for part in (*component["shards"], *component.get("fragment_shards", []))]
        storage = _storage_with_catalog_bytes(seed, sum(item["bytes"] for item in catalog_files))
        context = materialize(seed["run_context"])
        context["run_id"] = run_context.get("run_id", context.get("run_id"))
        native, allowance, issues = seed["native_coverage"], seed["allowance"], seed["issues"]
        errors = [item for item in issues if item.get("kind") in {"execution", "publication"} and item.get("severity") == "error"]
        unfinished = not native["complete"] or not allowance.get("complete", False) or any(item.get("severity") == "pending" for item in issues)
        limited = bool(issues or any(record.get("limitation") for record in records))
        state = "failed" if errors else "blocked" if unfinished else "complete_with_limitations" if limited else "complete"
        for name, value in (("STORAGE.json", storage), ("BASELINE.json", seed["baseline"]), ("MEASUREMENT_ALLOWANCE.json", allowance)):
            a._atomic_json(output / name, value)
        overview = _json(output / "OVERVIEW.json")
        overview.update(state=state, provisional=bool(unfinished or errors), generated_utc=a._now(), run_id=context.get("run_id"))
        a._atomic_json(output / "OVERVIEW.json", overview)
        a._atomic_text(output / "REPORT.md", a._report(repository, snapshot, records, context, seed["contributions"], seed["relationships"],
            seed["baseline"], storage, seed["measurements"], allowance, issues, catalogs, state))
        scope = context["source_scope"]
        counts = {"sources": len(records), "data_bearing_sources": sum(record.get("collection_state") != "Excluded from first version" for record in records),
                  "selected_sources_total": scope["selected_sources_total"], "supplied_sources_total": len(records),
                  "missing_sources": max(len(scope["missing_source_rows"]), scope["selected_sources_total"] - len(records)),
                  "asset_records": seed["source_counts"]["assets"], "distinct_objects": len(seed["objects"]),
                  "products": count_by_name["products"], "tables": seed["source_counts"]["tables"], "schemas": count_by_name["schemas"],
                  "schema_field_entries": count_by_name["fields"], "relationships": count_by_name["relationships"], "issues": len(issues),
                  "execution_errors": len(errors), "native_sources_complete": native["sources_complete"], "native_sources_pending": native["sources_pending"],
                  "measurement_groups_total": allowance.get("planned_groups", 0), "measurement_groups_complete": allowance.get("groups_completed", 0),
                  "measurement_groups_pending": allowance.get("groups_pending", 0), "decisions": count_by_name["decisions"],
                  "owner_decisions_pending": sum(bool(item.get("owner_input_required")) for item in issues),
                  "known_retained_bytes": storage["retained_native_objects"]["known_bytes"], "unknown_object_sizes": storage["retained_native_objects"]["unknown_objects"],
                  "new_probe_measurements": allowance.get("samples_measured", 0)}
        stage_results = {stage: {"state": "failed" if errors else "partial" if unfinished else "complete_with_limitations" if limited else "complete"} for stage in ("C", "D", "E", "F")}
        failed_rows = {item["row"] for item in errors if item.get("row") is not None}
        pending_rows = set(allowance.get("rows_with_pending_measurements", []))
        assessed = sorted(set(native["complete_source_rows"]) - failed_rows - pending_rows) if not scope["unexpected_source_rows"] and not any(item.get("row") is None for item in errors) else []
        written_names = ("STORAGE.json", "BASELINE.json", "MEASUREMENT_ALLOWANCE.json", "OVERVIEW.json", "REPORT.md")
        output_metadata = {item["path"]: dict(item.items()) for item in seed.get("overview_metadata", [])}
        checkpoint = _json(Path(seed["workspace"]) / (seed["input_signature"] + "-metadata-checkpoint.json"), {})
        output_metadata.update({item["path"]: item for item in checkpoint.get("output_metadata", [])})
        output_metadata.update({item["path"]: item for item in catalog_files})
        output_metadata.update({item["path"]: item for item in _written_metadata(repository, [a._relative(repository, output / name) for name in written_names])})
        manifest = {"version": a.VERSION, "snapshot": snapshot, "run_id": context.get("run_id"), "generated_utc": a._now(), "state": state,
            "input": {key: value for key, value in context.items() if key not in {"measurement_scope", "source_overview"}},
            "counts": counts, "coverage_complete": scope["coverage_complete"], "source_scope": scope, "native_evidence_coverage": native,
            "executable_work_complete": not unfinished and not errors, "assessed_source_rows": assessed, "stage_results": stage_results, "catalogs": catalogs,
            "output_files": [{"path": name, "size_bytes": item.get("size_bytes", item.get("bytes")), "sha256": item["sha256"],
                              "identity_scope": "New census output; digest recorded while writing or once while validating a legacy checkpoint"} for name, item in sorted(output_metadata.items())],
            "measurement_allowance": allowance,
            "preservation": {"originals_retained": True, "semantic_transformations_applied": False, "master_constructed": False, "cleanup_executed": False},
            "validation": {"catalog_receipts_validated": True, "input_signature": seed["input_signature"], "catalog_shards_below_limit": True,
                           "catalog_reference_errors": len(seed["reference_issues"]), "checks_reused": "Existing source validation and completed component receipts retained"}}
        a._atomic_json(output / "MANIFEST.json", manifest)
        reference_ids = {item["issue_id"] for item in seed["reference_issues"]}
        result = {"state": state, "coverage_complete": scope["coverage_complete"] and native["complete"], "assessed_source_rows": assessed,
            "missing_source_rows": scope["missing_source_rows"], "issues": issues,
            "owner_questions": [{"key": item.get("code", item["issue_id"]), "title": "Original four-source baseline needs identification" if item.get("code") == "original_baseline_identity" else "Census decision needs owner input",
                                 "detail": item["message"] + ". " + item.get("next_action", ""), "issue_id": item["issue_id"]} for item in issues if item.get("owner_input_required")],
            "output_paths": sorted(set(output_metadata) | {a._relative(repository, output / "MANIFEST.json")}), "counts": counts, "stats": counts,
            "stage_results": stage_results, "contributions": seed["contributions"], "storage": storage, "measurement_allowance": allowance,
            "native_evidence_coverage": native, "repairable_issues": [item for item in errors if item.get("code") == "unfinished_representation_measurement" or item["issue_id"] in reference_ids],
            "stages_complete": [stage for stage, item in stage_results.items() if item["state"] in {"complete", "complete_with_limitations"}],
            "executable_work_complete": not unfinished and not errors, "input_signature": seed["input_signature"]}
        a._activity(emit, "Final census report and manifest assembled; publication can commit this consistent result", stage="F", operation="final report complete", done=len(catalogs), total=len(catalogs), unit="catalogs")
        return result
    finally:
        _close(records)
        seed.close()
