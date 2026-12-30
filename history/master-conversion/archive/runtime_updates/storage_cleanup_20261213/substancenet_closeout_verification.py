"""Verify completed census outputs and an already fetched Git publication.

This module does not run census work, fetch, commit, publish, or update status.
The caller holds the runtime's supervisor.lock and fetches origin/main through
the existing authenticated route immediately before final verification.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess


COMPLETE_STATES = {"complete", "complete_with_limitations"}
GIT_BLOB_LIMIT = 100 * 1024 * 1024


class CloseoutVerificationError(RuntimeError):
    """The saved evidence does not yet establish a published closeout."""


def _require(condition, message):
    if not condition:
        raise CloseoutVerificationError(message)


def _count(document, key):
    value = document.get(key)
    _require(type(value) is int and value >= 0, "Missing or invalid count: " + key)
    return value


def _rows(values, label):
    _require(isinstance(values, list) and all(type(value) is int and value > 0 for value in values),
             "Missing or invalid source rows: " + label)
    _require(len(values) == len(set(values)), "Duplicate source rows: " + label)
    return set(values)


def _git(repository, *arguments, allowed=(0,)):
    result = subprocess.run(["git", "-C", str(repository), *arguments], capture_output=True,
                            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})
    _require(result.returncode in allowed,
             "Git verification failed: " + " ".join(arguments[:3]))
    return result


def _file(repository, relative):
    _require(isinstance(relative, str) and bool(relative), "Invalid output reference")
    path = PurePosixPath(relative)
    _require(not path.is_absolute()
             and ".." not in path.parts and "\\" not in relative
             and not any(ord(character) < 32 for character in relative),
             "Unsafe output reference: " + str(relative))
    candidate = repository.joinpath(*path.parts)
    _require(candidate.resolve().is_relative_to(repository), "Output reference escapes repository: " + relative)
    _require(not any(item.is_symlink() for item in (candidate, *candidate.parents)
                     if item != repository and item.is_relative_to(repository)),
             "Output reference uses a symlink: " + relative)
    _require(candidate.is_file(), "Missing output: " + relative)
    _require(candidate.stat().st_size < GIT_BLOB_LIMIT, "Output still reaches the 100 MiB guard: " + relative)
    return candidate


def _document(repository, relative):
    try:
        with _file(repository, relative).open(encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, UnicodeError, ValueError) as error:
        raise CloseoutVerificationError("Cannot read JSON output: " + relative) from error
    _require(isinstance(value, dict), "Expected a JSON object: " + relative)
    return value


def expected_counts_from_checkpoint(checkpoint):
    """Capture immutable expectations before an agent edits closeout reports.

    Accepts census/latest.json or execution/latest.json. A stopped supervisor
    may say paused; its completed stages and durable census counters must agree.
    """
    report = checkpoint.get("census", checkpoint)
    _require(isinstance(report.get("run_id"), str) and bool(report["run_id"])
             and isinstance(report.get("snapshot"), str) and bool(report["snapshot"]),
             "Original checkpoint lacks its census identity")
    counters, allowance = report.get("counters", {}), report.get("probe_allowance", {})
    sources, data_sources = _count(counters, "sources_total"), _count(counters, "data_sources_total")
    groups = _count(allowance, "planned_groups")
    _require(sources > 0 and data_sources <= sources, "Original checkpoint has invalid source totals")
    _require(set(report.get("stages_finished", [])) == set("ABCDEF"), "Original checkpoint has unfinished census stages")
    _require(_count(counters, "sources_inventoried") == sources
             and _count(counters, "sources_profiled") == data_sources
             and _count(counters, "sources_profile_pending") == 0,
             "Original checkpoint has unfinished source metadata")
    _require(_count(allowance, "groups_completed") == groups and _count(allowance, "groups_pending") == 0
             and allowance.get("complete") is True, "Original checkpoint has unfinished measurements")
    values = report.get("sources", [])
    selected = _rows([item.get("row") for item in values], "original checkpoint")
    _require(len(selected) == sources, "Original checkpoint source identities do not match its total")
    return {"sources": sources, "data_bearing_sources": data_sources, "measurement_groups_total": groups,
            "selected_source_rows": sorted(selected), "source_run_id": report.get("run_id"),
            "snapshot": report.get("snapshot")}


def verify_closeout(repository, snapshot, source_run_id=None, expected_counts=None):
    """Return completion evidence only when the local result is on origin/main.

    expected_counts should come from expected_counts_from_checkpoint(), captured
    before any transformation. Existing catalog bodies are not rehashed: their
    committed presence, saved sizes, and absence of local edits are checked.
    Rewritten core documents are checked against their recorded SHA-256 digests.
    """
    repository = Path(repository).expanduser().resolve()
    _require(isinstance(snapshot, str) and bool(snapshot) and PurePosixPath(snapshot).name == snapshot
             and snapshot not in {".", ".."} and "\\" not in snapshot, "Invalid snapshot name")
    prefix = "census/" + snapshot + "/"
    manifest = _document(repository, prefix + "MANIFEST.json")
    allowance = _document(repository, prefix + "MEASUREMENT_ALLOWANCE.json")
    baseline = _document(repository, prefix + "BASELINE.json")
    overview = _document(repository, prefix + "OVERVIEW.json")
    progress = _document(repository, prefix + "progress.json")
    _document(repository, prefix + "STORAGE.json")
    expectations = dict(expected_counts or {})
    source_run_id = source_run_id or expectations.get("source_run_id") or manifest.get("run_id")
    _require(isinstance(source_run_id, str) and bool(source_run_id), "Missing original census run identity")
    _require(expectations.get("source_run_id", source_run_id) == source_run_id, "Expected checkpoint belongs to another census run")
    _require(expectations.get("snapshot", snapshot) == snapshot, "Expected checkpoint belongs to another snapshot")
    for label, document in (("manifest", manifest), ("overview", overview), ("progress", progress)):
        _require(document.get("snapshot") == snapshot and document.get("run_id") == source_run_id,
                 label + " belongs to another census run or snapshot")
    _require(manifest.get("state") in COMPLETE_STATES and manifest.get("executable_work_complete") is True
             and manifest.get("coverage_complete") is True, "Manifest does not establish completed executable work")
    _require(overview.get("state") in COMPLETE_STATES and overview.get("provisional") is False,
             "Overview is still provisional or incomplete")
    counts = manifest.get("counts", {})
    sources, data_sources = _count(counts, "sources"), _count(counts, "data_bearing_sources")
    groups = _count(counts, "measurement_groups_total")
    _require(sources > 0 and data_sources <= sources, "Invalid manifest source totals")
    for key, actual in (("sources", sources), ("data_bearing_sources", data_sources), ("measurement_groups_total", groups)):
        _require(key not in expectations or expectations[key] == actual, "Completed checkpoint total changed: " + key)
    for key in ("missing_sources", "execution_errors", "native_sources_pending", "measurement_groups_pending"):
        _require(_count(counts, key) == 0, "Manifest retains unfinished work: " + key)
    _require(_count(counts, "measurement_groups_complete") == groups, "Manifest measurement totals disagree")
    scope, native = manifest.get("source_scope", {}), manifest.get("native_evidence_coverage", {})
    selected = _rows(scope.get("selected_source_rows"), "selected sources")
    _require(len(selected) == sources and _rows(scope.get("supplied_source_rows"), "supplied sources") == selected
             and _rows(manifest.get("assessed_source_rows"), "assessed sources") == selected,
             "Selected, supplied, and assessed source identities disagree")
    _require("selected_source_rows" not in expectations or set(expectations["selected_source_rows"]) == selected,
             "Completed checkpoint source identities changed")
    _require(scope.get("coverage_complete") is True and not scope.get("missing_source_rows")
             and not scope.get("unexpected_source_rows")
             and _count(scope, "selected_sources_total") == sources
             and _count(scope, "supplied_sources_total") == sources, "Source coverage remains incomplete")
    _require(native.get("complete") is True and _count(native, "sources_complete") == sources
             and _count(native, "sources_pending") == 0 and not native.get("pending_sources")
             and _rows(native.get("complete_source_rows"), "native metadata") == selected,
             "Native metadata coverage remains incomplete")
    _require(all(manifest.get("stage_results", {}).get(stage, {}).get("state") in COMPLETE_STATES for stage in "CDEF"),
             "Manifest analysis stages remain incomplete")
    _require(allowance.get("complete") is True and _count(allowance, "planned_groups") == groups
             and _count(allowance, "groups_completed") == groups and _count(allowance, "groups_pending") == 0
             and not allowance.get("rows_with_pending_measurements"), "Measurement allowance remains incomplete")
    for key in ("groups_running", "groups_failed", "groups_blocked", "groups_resumable_pending"):
        _require(key not in allowance or _count(allowance, key) == 0, "Measurement allowance retains unfinished work: " + key)
    _require(not isinstance(allowance.get("pending"), list) or not allowance["pending"],
             "Measurement allowance retains pending group details")
    embedded = manifest.get("measurement_allowance", {})
    if "planned_groups" in embedded:
        _require(all(embedded.get(key) == allowance.get(key) for key in ("planned_groups", "groups_completed", "groups_pending", "complete")),
                 "Manifest and measurement allowance summaries disagree")
    baseline_state = re.sub(r"[\s-]+", "_", str(baseline.get("state", "")).strip().lower())
    explicit_waiver = baseline_state in {"not_applicable", "out_of_scope", "waived", "not_required", "excluded_from_scope"}
    explicit_waiver |= baseline.get("applicable") is False and baseline.get("comparison_required") is False
    _require(explicit_waiver and not baseline.get("source_rows"),
             "Earlier baseline comparison is not explicitly outside the current census scope")
    _require(set(progress.get("stages_finished", [])) == set("ABCDEF") and not progress.get("workers"),
             "Published progress retains unfinished stages or active workers")
    counters = progress.get("counters", {})
    for key, expected in (("sources_total", sources), ("data_sources_total", data_sources),
                          ("sources_inventoried", sources), ("sources_profiled", data_sources),
                          ("sources_assessed", sources), ("sources_profile_pending", 0),
                          ("running", 0), ("failed", 0), ("blocked", 0)):
        _require(_count(counters, key) == expected, "Published source progress disagrees: " + key)
    reported_allowance = progress.get("probe_allowance", {})
    for key, expected in (("planned_groups", groups), ("groups_completed", groups), ("groups_pending", 0)):
        _require(_count(reported_allowance, key) == expected, "Published measurement progress disagrees: " + key)

    collection_path = repository / "collection_records/execution/collection-closeout.json"
    if collection_path.is_file():
        collection = _document(repository, "collection_records/execution/collection-closeout.json")
        _require(collection.get("collection_closed") is True and not collection.get("remaining_rows")
                 and collection.get("snapshot") == snapshot and collection.get("counts", {}).get("selected") == sources,
                 "Result disagrees with the saved closed collection")
    report_path = _file(repository, prefix + "REPORT.md")
    report_text = " ".join(report_path.read_text(encoding="utf-8").casefold().split())
    _require(bool(report_text) and "the original four-source comparison is explicitly deferred pending its source identities" not in report_text
             and "the original four-source construction was not identified from an explicit available specification. that decision remains open." not in report_text,
             "Final report still presents the waived baseline as unfinished work")
    references = {}
    def remember(item):
        _require(isinstance(item, dict) and isinstance(item.get("path"), str), "Malformed output reference")
        relative = item["path"]
        size = item.get("size_bytes", item.get("bytes"))
        _require(type(size) is int and size >= 0 and re.fullmatch(r"[0-9a-f]{64}", str(item.get("sha256", ""))),
                 "Output reference lacks size or SHA-256: " + relative)
        _require(relative not in references or references[relative] == (size, item["sha256"]),
                 "Conflicting output references: " + relative)
        references[relative] = (size, item["sha256"])
    _require(isinstance(manifest.get("output_files"), list) and manifest["output_files"], "Manifest has no output inventory")
    for item in manifest["output_files"]:
        remember(item)
    catalogs = {}
    count_fields = {"sources": "sources", "products": "products", "assets": "asset_records", "tables": "tables",
                    "schemas": "schemas", "fields": "schema_field_entries", "relationships": "relationships",
                    "issues": "issues", "decisions": "decisions"}
    for catalog in manifest.get("catalogs", []):
        _require(isinstance(catalog, dict) and isinstance(catalog.get("shards"), list), "Malformed catalog reference")
        name = catalog.get("name")
        _require(isinstance(name, str) and name and name not in catalogs, "Missing or duplicate catalog identity")
        catalog_records = _count(catalog, "records")
        catalogs[name] = catalog
        count_field = count_fields.get(name)
        if count_field in counts:
            _require(catalog_records == _count(counts, count_field), "Catalog count disagrees with manifest: " + name)
        if all("records" in item for item in catalog["shards"]):
            _require(sum(_count(item, "records") for item in catalog["shards"]) == catalog_records,
                     "Catalog and shard record totals disagree: " + name)
        for item in [*catalog["shards"], *catalog.get("fragment_shards", [])]:
            remember(item)

    def check_compact_reference(value, label):
        if not isinstance(value, dict):
            return
        for key in ("catalog", "catalog_name", "catalog_reference"):
            target = value.get(key)
            if isinstance(target, dict):
                check_compact_reference(target, label)
            elif isinstance(target, str):
                if target in catalogs:
                    if "records" in value:
                        _require(_count(value, "records") == catalogs[target]["records"],
                                 "Compact reference record count disagrees: " + label)
                else:
                    relative = target if target.startswith("census/") else prefix + target
                    _require(relative in references, "Compact reference has no catalog or output: " + target)
        for key in ("path", "file"):
            target = value.get(key)
            if isinstance(target, str):
                relative = target if target.startswith("census/") else prefix + target
                _require(relative in references, "Compact reference is absent from the manifest: " + target)
                expected_size, expected_digest = references[relative]
                size = value.get("size_bytes", value.get("bytes"))
                _require(size is None or size == expected_size, "Compact reference has stale size: " + label)
                _require("sha256" not in value or value["sha256"] == expected_digest,
                         "Compact reference has stale SHA-256: " + label)
        for item in value.get("shards", []):
            check_compact_reference(item, label)
    check_compact_reference(embedded, "measurement_allowance")
    for name in ("predictions", "native_retained", "pending"):
        check_compact_reference(allowance.get(name), name)
    core = [prefix + name for name in ("MANIFEST.json", "BASELINE.json", "MEASUREMENT_ALLOWANCE.json",
                                      "REPORT.md", "OVERVIEW.json", "STORAGE.json", "progress.json")]
    for relative in core[1:-1]:
        _require(relative in references, "Manifest omits core output metadata: " + relative)
    for relative, (size, _) in references.items():
        _require(relative.startswith(prefix), "Census output reference leaves this snapshot: " + relative)
        _require(_file(repository, relative).stat().st_size == size, "Output size differs from saved metadata: " + relative)
    for relative in core:
        if relative in references:
            digest = hashlib.sha256()
            with _file(repository, relative).open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            _require(digest.hexdigest() == references[relative][1], "Changed core output has stale SHA-256: " + relative)

    result_commit = _git(repository, "rev-parse", "--verify", "HEAD").stdout.decode().strip()
    remote_commit = _git(repository, "rev-parse", "--verify", "refs/remotes/origin/main").stdout.decode().strip()
    _require(_git(repository, "merge-base", "--is-ancestor", result_commit, remote_commit, allowed=(0, 1)).returncode == 0,
             "Result commit is not confirmed on the fetched origin/main")
    tree = {}
    for row in _git(repository, "ls-tree", "-r", "-l", "-z", result_commit, "--", prefix).stdout.split(b"\0"):
        if row:
            descriptor, name = row.split(b"\t", 1)
            mode, kind, identity, size = descriptor.split()
            tree[name.decode()] = (mode.decode(), kind.decode(), identity.decode(), int(size) if size.isdigit() else None)
    required_paths = set(core) | set(references)
    for relative in required_paths:
        entry = tree.get(relative)
        _require(entry is not None and entry[0] in {"100644", "100755"} and entry[1] == "blob",
                 "Required output is absent from the result commit: " + relative)
        _require(entry[3] < GIT_BLOB_LIMIT and entry[3] == _file(repository, relative).stat().st_size,
                 "Committed output size disagrees: " + relative)
    identities = _git(repository, "hash-object", "--no-filters", "--", *core).stdout.decode().splitlines()
    _require(len(identities) == len(core), "Git did not return all core document identities")
    for relative, identity in zip(core, identities):
        _require(identity == tree[relative][2], "Core output differs from committed bytes: " + relative)
    dirty = {item.decode() for item in _git(repository, "diff", "--name-only", "-z", "HEAD", "--", prefix).stdout.split(b"\0") if item}
    _require(not (dirty & required_paths), "Required output has uncommitted changes: " + ", ".join(sorted(dirty & required_paths)))
    return {"verified": True, "state": manifest["state"], "snapshot": snapshot, "source_run_id": source_run_id,
            "result_commit": result_commit, "remote_main_commit": remote_commit,
            "counts": {"sources": sources, "data_bearing_sources": data_sources, "measurement_groups_total": groups,
                       "measurement_groups_complete": groups, "measurement_groups_pending": 0},
            "baseline_state": baseline_state, "verified_output_files": len(required_paths),
            "original_status_needs_update": progress.get("state") not in COMPLETE_STATES,
            "catalog_validation": "Committed presence, saved sizes, and no local edits; existing catalog bodies not rehashed",
            "checked_utc": datetime.now(timezone.utc).isoformat()}
