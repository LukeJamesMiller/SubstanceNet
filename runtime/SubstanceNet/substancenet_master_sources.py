"""Private source-document companion and one entry point for retained masters.

Rows keep their existing snmr-v1 identities. A compact namespace/table locator
joins them to source-document rows; billions of row-level copies are unnecessary.
Building the companion reads retained metadata, never originals or Parquet.
"""
import argparse
from contextlib import contextmanager
import csv
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import uuid

from substancenet_master_catalog import EVIDENCE_REVISION
from substancenet_master_coverage import collect_file_coverage, _readonly, _signature, _utc_now
from substancenet_master_data import (MasterDataError, MasterInterface, RECORD_ID_COLUMN,
    RECORD_ORDINAL_COLUMN, _SHA256_PATTERN, _validate_manifest_metadata)
from substancenet_master_lehd_source_pairs import LEHD_SOURCE_PAIRS
from substancenet_master_parallel import private_output_mount
from substancenet_master_reconcile import matches_schema


VERSION = 2
LEHD_ROOT = "vertical-aggregate"
LEHD_GENERIC_ROOT = "row-56-parquet-batch"


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _inside(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError("Expected an existing work-relative metadata path")
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Metadata path escapes the established work directory")
    return path


@contextmanager
def _private_text(path):
    # Text exports are immutable once created. An existing path may point
    # to an inode shared with a superseded source-map generation.
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY,
                         0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as stream:
        yield stream
        stream.flush()
        os.fsync(stream.fileno())


def _write_json(path, value):
    pending = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    with _private_text(pending) as stream:
        stream.write(_json(value) + "\n")
    pending.replace(path)


def _candidates(work):
    candidates = {}
    validated = hashlib.sha256()
    journal = work / "parallel_batches.sqlite3"
    if journal.is_file():
        with _readonly(journal) as source:
            for row in source.execute("""
                SELECT family,task_id,json_extract(payload,'$.output_root'),json_extract(payload,'$.manifest'),
                       json_extract(payload,'$.build_fingerprint'),json_extract(payload,'$.request_fingerprint'),rows
                FROM jobs WHERE state='validated' AND family NOT LIKE '%-private-pilot'
                ORDER BY task_id,updated_utc DESC,family"""):
                # Use the same ordered projection that selects the active build.
                # Counts cannot distinguish changed tables or alternate receipts.
                validated.update(_json(row).encode("utf-8"))
                family, task, output_root, manifest, fingerprint, request, rows = row
                candidates.setdefault(task, []).append({"output_root": output_root or family + "-batch",
                    "manifest": manifest, "build_fingerprint": fingerprint, "receipt_kind": "canonical_validated_job",
                    "family": family, "request_fingerprint": request, "rows": rows})
    reconciliation = work / "output-reconciliation.jsonl"
    if reconciliation.is_file():
        with reconciliation.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                item = json.loads(line)
                if item.get("state") == "candidate" and item.get("physical_status") == "retained_output_candidate" and item.get("table_id"):
                    candidates.setdefault(item["table_id"], []).append({"output_root": item.get("output_root"),
                        "manifest": item.get("manifest"), "build_fingerprint": item.get("fingerprint"),
                        "receipt_kind": "reconciled_output_link"})
    return candidates, validated.hexdigest()


def _projection(work, task, candidate, expected, cache, *, manifest_sha256=None):
    root = _inside(work, candidate["output_root"])
    name = candidate["manifest"]
    if not isinstance(name, str):
        raise ValueError("Validated task has no retained manifest link")
    # Reconciliation stores work-relative paths; batch receipts use root-relative paths.
    from_work = _inside(work, name)
    manifest_path = from_work if from_work.is_relative_to(root) else _inside(root, name)
    relative_manifest = manifest_path.relative_to(work).as_posix()
    signature = _signature(manifest_path)
    if signature is None:
        raise ValueError("Retained table manifest is missing")
    existing = cache.execute("SELECT signature,locator,document FROM projections WHERE path=?", (relative_manifest,)).fetchone()
    if manifest_sha256 is None and existing and json.loads(existing[0]) == signature:
        locator, document = json.loads(existing[1]), json.loads(existing[2])
    else:
        content = manifest_path.read_bytes()
        if manifest_sha256 is not None and hashlib.sha256(content).hexdigest() != manifest_sha256:
            raise ValueError("Manifest digest differs from the exact verified LEHD build")
        metadata = json.loads(content.decode("utf-8"))
        _validate_manifest_metadata(metadata)
        descriptor = metadata["descriptor"]
        artifact = descriptor["artifact"]
        identity = metadata["record_identity"]
        namespace = identity["namespace"]
        if (len(namespace) != 64 or any(character not in "0123456789abcdef" for character in namespace)
                or type(metadata["row_count"]) is not int or metadata["row_count"] < 0
                or type(identity["first_native_ordinal"]) is not int or identity["first_native_ordinal"] <= 0):
            raise ValueError("Retained table has an invalid native record identity")
        document_key = [descriptor["source_occurrence_id"], artifact["artifact_id"], artifact.get("sha256")]
        document_id = "snsd-v1:" + hashlib.sha256(_json(document_key).encode("utf-8")).hexdigest()
        detail = descriptor.get("metadata", {})
        provenance = detail.get("source_provenance", {})
        census_asset = detail.get("census_asset") or provenance.get("census_asset", {})
        document = {
            "source_document_id": document_id, "source_row": descriptor["source_row"],
            "source_occurrence_id": descriptor["source_occurrence_id"], "artifact_id": artifact["artifact_id"],
            "census_asset_id": artifact.get("asset_id", artifact["artifact_id"]), "artifact": artifact,
            "role": census_asset.get("role", detail.get("source_role")),
            "logical_original": census_asset.get("logical_original", detail.get("logical_original")),
            "scientific_scope": census_asset.get("scientific_scope"),
            "source_provenance": {key: value for key, value in provenance.items() if key != "census_asset"},
        }
        files = []
        for item in metadata["data_files"]:
            if item.get("relative_path"):
                target = _inside(root, item["relative_path"])
                files.append({"path": target.relative_to(work).as_posix(), "size_bytes": item["size"], "sha256": item.get("sha256")})
            elif item.get("external_path"):
                files.append({"external_path": item["external_path"], "size_bytes": item["size"], "sha256": item.get("sha256")})
            else:
                raise ValueError("Retained Parquet member has no location")
        if not files:
            raise ValueError("Retained table has no Parquet members")
        locator = {
            "table_id": descriptor["table_id"], "master_table_id": metadata["master_table_id"],
            "build_fingerprint": metadata["build_fingerprint"], "schema_id": descriptor["schema_id"],
            "census_schema_id": detail.get("census_table", {}).get("schema_id", descriptor["schema_id"]),
            "record_namespace": namespace, "record_id_template": "snmr-v1:" + namespace + ":<native_record_ordinal>",
            "source_document_id": document_id, "source_row": descriptor["source_row"],
            "census_asset_id": document["census_asset_id"], "source_occurrence_id": descriptor["source_occurrence_id"],
            "row_count": metadata["row_count"], "first_native_ordinal": identity["first_native_ordinal"],
            "locator_convention": identity["locator_convention"], "native_table": descriptor["native_table"],
            "reader": descriptor["reader"], "output_root": root.relative_to(work).as_posix(),
            "table_manifest": relative_manifest, "manifest_signature": signature,
            "data_files": files, "lineage_level": metadata.get("lineage_level"),
            "lineage_gaps": metadata.get("lineage_gaps", []), "package_mapping_gaps": metadata.get("package_mapping_gaps", []),
            "disposition": metadata.get("disposition"), "state": metadata.get("state"),
            "first_field_id": descriptor["fields"][0]["field_id"] if descriptor.get("fields") else None,
            "private_input_review_pending": bool(detail.get("private_input_review_pending")),
        }
        for key in ("ordinal_runs", "worksheet_member"):
            if key in identity:
                locator[key] = identity[key]
        # Validate expanded schemas using the existing census-binding rule.
        source, asset, schema = expected
        if not matches_schema(descriptor, task, source, schema):
            raise ValueError("Retained table schema differs from frozen census binding")
        cache.execute("INSERT OR REPLACE INTO projections VALUES (?,?,?,?)",
                      (relative_manifest, _json(signature), _json(locator), _json(document)))
    source, asset, schema = expected
    if (locator["table_id"], locator["source_row"], locator["census_asset_id"]) != (task, source, asset):
        raise ValueError("Retained output differs from exact census table/source/asset identity")
    if locator["schema_id"] != schema and locator["census_schema_id"] != schema:
        raise ValueError("Retained table schema no longer matches the indexed census")
    if candidate.get("build_fingerprint") and candidate["build_fingerprint"] != locator["build_fingerprint"]:
        raise ValueError("Retained output fingerprint differs from its receipt")
    locator["receipt_kind"] = candidate["receipt_kind"]
    return locator, document


def _lehd_pair(work, task, binding, candidates, expected, cache):
    """Return the two real locators only after the exact frozen pair is relinked."""
    relinks = [item for item in candidates.get(binding.relink_task, ()) if item.get("family") == "lehd"]
    if not relinks:
        return None  # A held or absent historical receipt does not activate the preference.
    relink, = relinks
    if (relink["output_root"], relink["manifest"], relink["request_fingerprint"], relink["rows"],
            relink["build_fingerprint"]) != (
            LEHD_ROOT, binding.aggregate_manifest, binding.request_fingerprint, binding.row_count,
            Path(binding.aggregate_manifest).parent.name):
        raise ValueError("Validated LEHD relink differs from the verified receipt")
    generic = next((item for item in candidates.get(task, ()) if item.get("family") == "row-56-parquet"
                    and (item["output_root"], item["manifest"], item["rows"], item["build_fingerprint"]) == (
                        LEHD_GENERIC_ROOT, binding.generic_manifest, binding.row_count,
                        Path(binding.generic_manifest).parent.name)), None)
    if generic is None:
        raise ValueError("Exact validated generic LEHD receipt is missing")
    selected, selected_doc = _projection(work, task, dict(relink, receipt_kind="verified_lehd_relink"), expected,
                                         cache, manifest_sha256=binding.aggregate_sha256)
    alternate, generic_doc = _projection(work, task, generic, expected, cache, manifest_sha256=binding.generic_sha256)
    selected_files = [(item["sha256"], item["size_bytes"]) for item in selected["data_files"]]
    alternate_files = [(item["sha256"], item["size_bytes"]) for item in alternate["data_files"]]
    if (selected["master_table_id"] != alternate["master_table_id"] or selected_files != alternate_files
            or selected["row_count"] != binding.row_count or alternate["row_count"] != binding.row_count
            or selected["record_namespace"] == alternate["record_namespace"]
            or selected["lineage_level"] != "input_tables_and_transformation"
            or alternate["lineage_level"] != "direct_record_field"
            or selected_doc["source_document_id"] != generic_doc["source_document_id"]
            or selected_doc["artifact"] != generic_doc["artifact"]):
        raise ValueError("Verified LEHD manifests no longer form the same native table and source document")
    # The generic build carries richer census document metadata. Each namespace
    # still traces through its own descriptor and field mappings.
    return selected, generic_doc, alternate


def _add_locator(index, locator, document, alternate=None):
    document_id = document["source_document_id"]
    prior = index.execute("SELECT payload FROM documents WHERE source_document_id=?", (document_id,)).fetchone()
    if prior is not None and json.loads(prior[0])["artifact"] != document["artifact"]:
        raise ValueError("One source-document identity has conflicting artifact metadata")
    for item in (locator, alternate) if alternate is not None else (locator,):
        namespace = item["record_namespace"]
        if index.execute("""SELECT 1 FROM tables WHERE record_namespace=?
                            UNION ALL SELECT 1 FROM alternate_namespaces WHERE record_namespace=?""",
                         (namespace, namespace)).fetchone():
            raise ValueError("Two distinct retained locators share one native record namespace")
    index.execute("INSERT OR IGNORE INTO documents VALUES (?,?)", (document_id, _json(document)))
    index.execute("INSERT INTO tables VALUES (?,?,?,?,?)", (locator["record_namespace"], locator["table_id"],
                  locator["master_table_id"], document_id, _json(locator)))
    if alternate is not None:
        index.execute("INSERT INTO alternate_namespaces VALUES (?,?,?)",
                      (alternate["record_namespace"], locator["table_id"], _json(alternate)))


def _input_revision(work):
    inventory = work / "inputs/input_inventory.json"
    if not inventory.is_file():
        return None
    return json.loads(inventory.read_text(encoding="utf-8")).get("evidence_revision")


def _journal_signature(work):
    value = _signature(work / "parallel_batches.sqlite3", database=True)
    # Opening a checkpointed WAL database for reading can recreate an empty WAL.
    if value["wal"] and value["wal"][2] == 0:
        value["wal"] = None
    return value


def _source_signatures(work, active_bindings):
    signatures = {name: _signature(work / name, database=name.endswith(".sqlite3")) for name in
            ("inputs/catalog.sqlite3", "output-reconciliation.jsonl", "inputs/input_inventory.json")}
    signatures["parallel_batches.sqlite3"] = _journal_signature(work)
    signatures["fbi_ddl_inventory"] = _signature(work / "release/provenance/fbi-ddl/inventory.json")
    if active_bindings:
        # These exact paired dependencies can change without a journal update.
        # Stat only the scoped manifests; a rebuild checks their pinned digests.
        signatures["lehd_pairs"] = hashlib.sha256(_json([
            (task, binding, _signature(work / LEHD_ROOT / binding.aggregate_manifest),
             _signature(work / LEHD_GENERIC_ROOT / binding.generic_manifest))
            for task, binding in sorted(active_bindings.items())
        ]).encode("utf-8")).hexdigest()
    return signatures


def _retained_generation(work, previous, input_revision):
    """Check the few map members, without opening table or Parquet payloads."""
    files = previous.get("files", {})
    result = previous.get("result", {})
    if (previous.get("version") != VERSION or previous.get("kind") != "private_master_source_documents"
            or not isinstance(previous.get("source_signatures"), dict) or not previous.get("generation")
            or previous.get("input_revision") != input_revision or result.get("input_revision") != input_revision
            or not result.get("counts") or result["counts"] != previous.get("counts")
            or result.get("state") not in {"prepared", "partial"}
            or not {"documents", "documents_csv", "locators", "index", "unresolved"} <= files.keys()):
        return False
    for name, item in files.items():
        path = _inside(work, item["path"])
        actual = _signature(path)
        if (result.get(name) != item["path"] or actual is None or not path.is_file()
                or actual[2] != item.get("size_bytes") or item.get("signature", actual) != actual):
            return False
    return True


def build_source_document_map(work_directory):
    """Build/reuse private document and native-row locator metadata atomically."""
    work = Path(work_directory).resolve()
    if not (work / "inputs/catalog.sqlite3").is_file():
        raise ValueError("Existing census index is required; no new census is requested")
    lock = os.open(work / "source-map.lock", os.O_CREAT | os.O_RDWR, 0o600)
    volume_fd = None
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        input_revision = _input_revision(work)
        active_bindings = LEHD_SOURCE_PAIRS if input_revision == EVIDENCE_REVISION else {}
        signatures = _source_signatures(work, active_bindings)
        output_volume = private_output_mount(work)
        if output_volume is not None:
            # Availability is checked even on cache hits; don't publish a new
            # map omitting accepted records just because a mount was lost.
            volume_fd = os.open(output_volume, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            volume = os.fstat(volume_fd)
            if volume.st_dev == work.stat().st_dev:
                raise ValueError(f'Output volume disappeared before source-map assembly: {output_volume}')
            signatures['private_output_mount'] = [volume.st_dev, volume.st_ino]
        entrypoint = work / "master-entrypoint.json"
        previous = {}
        if entrypoint.is_file():
            previous = json.loads(entrypoint.read_text(encoding="utf-8"))
        retained = _retained_generation(work, previous, input_revision)
        if retained and previous["source_signatures"] == signatures:
            return dict(previous["result"], cache_state="unchanged")
        candidates, validated = _candidates(work)
        # Unrelated job transitions and WAL checkpoints can change the SQLite
        # signature without changing a single validated locator. Only refresh
        # the small entry point in that case. Keep all other guards in force.
        journal = "parallel_batches.sqlite3"
        if (retained and previous["result"]["state"] == "prepared" and signatures[journal]["file"]
                and previous.get("validated_receipts_sha256") == validated
                and {**previous["source_signatures"], journal: signatures[journal]} == signatures):
            if _journal_signature(work) != signatures[journal]:
                raise ValueError("Conversion journal changed while checking map reuse")
            _write_json(entrypoint, dict(previous, source_signatures=signatures))
            return dict(previous["result"], cache_state="unchanged")
        with _readonly(work / "inputs/catalog.sqlite3") as source:
            known = {identity: (source_row, asset, schema) for identity, source_row, asset, schema in source.execute(
                "SELECT identity,source_row,asset_id,schema_id FROM records WHERE catalog='tables'")}
        # Include an exact relink even if its generic job has disappeared: report
        # the broken pair instead of silently ignoring it.
        tasks = set(candidates) | {task for task, binding in active_bindings.items()
                                  if binding.relink_task in candidates}
        generation = uuid.uuid4().hex
        directory = work / "source-map" / generation
        directory.parent.mkdir(exist_ok=True, mode=0o700)
        directory.mkdir(parents=True, mode=0o700)
        index_path = directory / "source-documents.sqlite3"
        cache_path = work / "source-map-cache.sqlite3"
        cache = sqlite3.connect(cache_path)
        os.chmod(cache_path, 0o600)
        index = sqlite3.connect(index_path)
        os.chmod(index_path, 0o600)
        issues, table_count, data_files, ignored, alternate_count = [], 0, 0, 0, 0
        try:
            cache.execute("CREATE TABLE IF NOT EXISTS projections(path TEXT PRIMARY KEY,signature TEXT,locator TEXT,document TEXT)")
            index.executescript("""
                CREATE TABLE documents(source_document_id TEXT PRIMARY KEY,payload TEXT NOT NULL);
                CREATE TABLE tables(record_namespace TEXT PRIMARY KEY,table_id TEXT UNIQUE NOT NULL,
                    master_table_id TEXT NOT NULL,source_document_id TEXT NOT NULL,payload TEXT NOT NULL);
                CREATE INDEX master_table_ids ON tables(master_table_id);
                CREATE TABLE alternate_namespaces(record_namespace TEXT PRIMARY KEY, table_id TEXT UNIQUE NOT NULL
                    REFERENCES tables(table_id), payload TEXT NOT NULL);
                CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            """)
            with cache, index:
                for task in sorted(tasks):
                    if task not in known:
                        ignored += 1
                        continue
                    errors = []
                    preference_error = None
                    if task in active_bindings:
                        index.execute("SAVEPOINT lehd_pair")
                        try:
                            pair = _lehd_pair(work, task, active_bindings[task], candidates, known[task], cache)
                            if pair is not None:
                                _add_locator(index, *pair)
                        except (KeyError, TypeError, ValueError, OSError, sqlite3.IntegrityError) as error:
                            index.execute("ROLLBACK TO lehd_pair")
                            preference_error = "Verified LEHD preference not installed: " + str(error)
                        else:
                            if pair is not None:
                                table_count += 1
                                data_files += len(pair[0]["data_files"])
                                alternate_count += 1
                                continue
                        finally:
                            index.execute("RELEASE lehd_pair")
                    for candidate in candidates.get(task, ()):
                        try:
                            locator, document = _projection(work, task, candidate, known[task], cache)
                            _add_locator(index, locator, document)
                            table_count += 1
                            data_files += len(locator["data_files"])
                            break
                        except (KeyError, TypeError, ValueError, OSError, sqlite3.IntegrityError) as error:
                            errors.append(str(error))
                    else:
                        if not errors and not preference_error:
                            errors.append("No validated output candidate")
                        preference_error = "; ".join(filter(None, [preference_error, *dict.fromkeys(errors)]))
                    if preference_error:
                        issues.append({"table_id": task, "reason": preference_error[:500]})
                index.execute("INSERT INTO metadata VALUES ('input_revision',?)", (_json(input_revision),))
                index.execute("INSERT INTO metadata VALUES ('generation',?)", (_json(generation),))
            documents_path = directory / "source-documents.jsonl"
            csv_path = directory / "source-documents.csv"
            locators_path = directory / "table-locators.jsonl"
            columns = ["source_document_id", "artifact_id", "source_occurrence_id", "source_row", "sha256", "size_bytes", "source_path", "preserved_path", "package_id", "member_path", "role"]
            with _private_text(documents_path) as documents, _private_text(csv_path) as csv_stream:
                writer = csv.DictWriter(csv_stream, fieldnames=columns)
                writer.writeheader()
                for (payload,) in index.execute("SELECT payload FROM documents ORDER BY source_document_id"):
                    documents.write(payload + "\n")
                    document = json.loads(payload)
                    artifact = document["artifact"]
                    row = {key: document.get(key) for key in columns[:4]}
                    row.update({key: artifact.get(key) for key in ("sha256", "size_bytes", "source_path", "package_id", "member_path")})
                    row.update(preserved_path=artifact.get("path"), role=document.get("role"))
                    writer.writerow(row)
            with _private_text(locators_path) as locators:
                for (payload,) in index.execute("SELECT payload FROM tables ORDER BY table_id"):
                    locators.write(payload + "\n")
            document_count = index.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        finally:
            index.close()
            cache.close()
        issues_path = directory / "unresolved-links.jsonl"
        with _private_text(issues_path) as stream:
            for issue in issues:
                stream.write(_json(issue) + "\n")
        paths = {"documents": documents_path, "documents_csv": csv_path, "locators": locators_path,
                 "index": index_path, "unresolved": issues_path}
        ddl_inventory = work / "release/provenance/fbi-ddl/inventory.json"
        if input_revision == EVIDENCE_REVISION and ddl_inventory.is_file():
            paths["fbi_ddl_schema_reference_inventory"] = ddl_inventory
        result = {"state": "partial" if issues else "prepared", "manifest": entrypoint.name,
                  **{key: value.relative_to(work).as_posix() for key, value in paths.items()},
                  "counts": {"documents": document_count, "tables": table_count, "data_files": data_files,
                             "unresolved_tables": len(issues), "ignored_outside_catalog": ignored,
                             "alternate_namespaces": alternate_count},
                  "input_revision": input_revision, "public_release_ready": False, "cache_state": "refreshed"}
        manifest = {"version": VERSION, "kind": "private_master_source_documents", "generation": generation,
                    "created_utc": _utc_now(), "input_revision": input_revision, "expected_input_revision": EVIDENCE_REVISION,
                    "scope": "Existing source-native Parquet tables and a sibling document/row-locator index; originals and public upload packaging remain separate.",
                    "source_signatures": signatures, "validated_receipts_sha256": validated,
                    "counts": result["counts"], "result": result,
                    "files": {key: {"path": path.relative_to(work).as_posix(), "size_bytes": path.stat().st_size,
                                    "signature": _signature(path)} for key, path in paths.items()},
                    "private": True, "public_release_ready": False}
        _write_json(entrypoint, manifest)
        return result
    finally:
        if volume_fd is not None:
            os.close(volume_fd)
        os.close(lock)


class _SelectedMasterTable(MasterInterface):
    def __init__(self, root, metadata):
        self.root, self.table = root, metadata
        self._namespace_tables = {metadata["record_identity"]["namespace"]: metadata["master_table_id"]}

    def _table(self, identifier):
        if identifier not in {self.table["master_table_id"], self.table["descriptor"]["table_id"]}:
            raise MasterDataError("Requested identity differs from selected retained table")
        return self.table


class MasterSourceInterface:
    """Bounded private access across retained roots using exact existing IDs.

    Table IDs select only the scan locator. Namespaced record IDs can also
    trace through an alternate retained build and its own descriptor.
    """
    def __init__(self, entrypoint):
        entrypoint = Path(entrypoint).resolve()
        self.work = entrypoint.parent
        self.manifest = json.loads(entrypoint.read_text(encoding="utf-8"))
        if self.manifest.get("version") not in (1, VERSION) or self.manifest.get("kind") != "private_master_source_documents":
            raise ValueError("Unsupported private master entry point")
        self.index_path = _inside(self.work, self.manifest["files"]["index"]["path"])

    def _select(self, identifier, *, namespace=False):
        with _readonly(self.index_path) as index:
            if namespace:
                if self.manifest["version"] == 1:
                    found = index.execute("SELECT payload FROM tables WHERE record_namespace=?", (identifier,)).fetchall()
                else:
                    found = index.execute("""SELECT payload FROM tables WHERE record_namespace=?
                        UNION ALL SELECT payload FROM alternate_namespaces WHERE record_namespace=?""",
                        (identifier, identifier)).fetchall()
            else:
                found = index.execute("SELECT payload FROM tables WHERE table_id=? OR master_table_id=?", (identifier, identifier)).fetchall()
            if len(found) != 1:
                raise MasterDataError("Table/record identity is absent or ambiguous in this private master")
            locator = json.loads(found[0][0])
            document = json.loads(index.execute("SELECT payload FROM documents WHERE source_document_id=?", (locator["source_document_id"],)).fetchone()[0])
        path = _inside(self.work, locator["table_manifest"])
        if _signature(path) != locator["manifest_signature"]:
            raise MasterDataError("Retained table metadata changed after the source-document map was built")
        metadata = json.loads(path.read_text(encoding="utf-8"))
        _validate_manifest_metadata(metadata)
        if (metadata["master_table_id"], metadata["build_fingerprint"], metadata["record_identity"]["namespace"]) != (
                locator["master_table_id"], locator["build_fingerprint"], locator["record_namespace"]):
            raise MasterDataError("Retained table identity disagrees with source-document map")
        return _SelectedMasterTable(_inside(self.work, locator["output_root"]), metadata), locator, document

    def trace(self, record_id, field):
        try:
            prefix, namespace, ordinal = record_id.split(":")
        except (ValueError, AttributeError) as error:
            raise MasterDataError("Invalid master record ID") from error
        if prefix != "snmr-v1":
            raise MasterDataError("Invalid master record ID")
        table, locator, document = self._select(namespace, namespace=True)
        result = table.trace(record_id, field)
        result["source_document_id"] = locator["source_document_id"]
        result["source_document"] = document
        return result

    def scan(self, table_id, *, columns=None, filters=None, batch_size=32768, include_record_id=True):
        table, locator, document = self._select(table_id)
        return table.scan(locator["master_table_id"], columns=columns, filters=filters,
                          batch_size=batch_size, include_record_id=include_record_id)


def _verify_native_sample(interface, locator, alternate):
    """Read one record and one field, then trace the ID the reader returned."""
    field = locator["first_field_id"]
    if not field:
        raise ValueError("No field to project")
    reader = interface
    if alternate:
        # Both retained LEHD builds share a table ID. Only namespace selects
        # the alternate descriptor, whose field IDs may be different.
        reader, _, _ = interface._select(locator["record_namespace"], namespace=True)
    batches = reader.scan(locator["master_table_id"], columns=[field], batch_size=1, include_record_id=True)
    batch = next(batches, None)
    if batch is None or batch.num_rows != 1 or batch.num_columns != 3:
        raise ValueError("Expected a single projected row with its identity")
    record_id = batch.column(0)[0].as_py()
    runs = locator.get("ordinal_runs")
    first = runs[0][0] if runs else locator["first_native_ordinal"]
    if record_id != f"snmr-v1:{locator['record_namespace']}:{first}" or batch.column(1)[0].as_py() != first:
        raise ValueError("First Parquet record disagrees with its retained native locator")
    traced = interface.trace(record_id, field)
    if (traced["source_document_id"] != locator["source_document_id"]
            or traced["master_table_id"] != locator["master_table_id"]
            or traced["master_record_id"] != record_id or traced["field"]["field_id"] != field
            or traced["native_selector"]["native_record_ordinal"] != first
            or batch.schema.names != [RECORD_ID_COLUMN, RECORD_ORDINAL_COLUMN, traced["field"]["master_column"]]
            or len(batch.column(2)) != 1):
        raise ValueError("Parquet record, projected field and document trace disagree")


def _transformation_issue(manifest_path):
    """Require only the retained operation and exact inputs on declared transformations."""
    lineage = json.loads(manifest_path.read_bytes())["descriptor"]["lineage"]
    transformation = lineage.get("transformation")
    if lineage.get("level") != "input_tables_and_transformation" or not isinstance(transformation, dict):
        return "missing transformation with exact inputs and operation"
    missing = []
    operation = transformation.get("operation")
    if not operation or (isinstance(operation, str) and not operation.strip()):
        missing.append("operation")
    inputs = transformation.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        missing.append("exact inputs")
    else:
        for number, item in enumerate(inputs, 1):
            if not isinstance(item, dict) or not any(
                    isinstance(item.get(key), str) and item[key].strip()
                    and _SHA256_PATTERN.fullmatch(str(item.get(digest, "")))
                    for key, digest in (("artifact_id", "sha256"), ("manifest_reference", "manifest_sha256"))):
                missing.append(f"exact artifact or manifest reference for input {number}")
                break
    return "missing " + ", ".join(missing) if missing else None


def verify_master_product(work_directory):
    """Check private data+document readiness independently of release packaging.

    Uses current census joins, retained exact table metadata, native-row locator
    coverage, Parquet presence/size and bounded representative access checks.
    """
    work = Path(work_directory).resolve()
    result = build_source_document_map(work)
    coverage = collect_file_coverage(work, force=True)
    issues = []
    if coverage.get("state") != "measured":
        issues.append("Current census file coverage is unavailable or stale")
    files = coverage.get("files", {})
    if not files.get("total") or any(files.get(key, 0) for key in ("partial", "pending", "blocked")):
        issues.append("Data files still have pending, partial or blocked native-table work")
    if coverage.get("tables", {}).get("without_matching_asset"):
        issues.append("Some frozen table IDs have no exact census asset mapping")
    if any(coverage.get("catalog", {}).get(name) for name in ("unkeyed_asset_records", "unkeyed_table_records")):
        issues.append("Some frozen census records have no source-qualified identity")
    if result["input_revision"] != EVIDENCE_REVISION:
        issues.append("Source-document map lacks the pinned frozen input revision")
    if result["counts"]["unresolved_tables"]:
        issues.append("Some completed tasks have unresolved source-document links")
    interface = MasterSourceInterface(work / result["manifest"])
    metadata = interface.manifest
    for member in metadata["files"].values():
        path = _inside(work, member["path"])
        if not path.is_file() or path.stat().st_size != member["size_bytes"]:
            issues.append("A source-document companion member is missing or changed")
    missing, bad_members, missing_locations, demonstrated = 0, 0, 0, set()
    attempted, samples, transformation_issues = set(), 0, 0
    with _readonly(interface.index_path) as index:
        measured = dict(documents=index.execute("SELECT COUNT(*) FROM documents").fetchone()[0],
                        tables=index.execute("SELECT COUNT(*) FROM tables").fetchone()[0],
                        alternate_namespaces=index.execute("SELECT COUNT(*) FROM alternate_namespaces").fetchone()[0])
        if any(measured[key] != result["counts"][key] for key in measured):
            issues.append("Source-document map counts differ from its entry point")
        recorded_revision = index.execute("SELECT value FROM metadata WHERE key='input_revision'").fetchone()
        if not recorded_revision or json.loads(recorded_revision[0]) != EVIDENCE_REVISION:
            issues.append("Source-document lookup index has another input revision")
        recorded_generation = index.execute("SELECT value FROM metadata WHERE key='generation'").fetchone()
        if not recorded_generation or json.loads(recorded_generation[0]) != metadata["generation"]:
            issues.append("Source-document lookup index belongs to another companion generation")
        mapped = {row[0] for row in index.execute("SELECT table_id FROM tables")}
        cache_path = work / "file-coverage.sqlite3"
        if cache_path.is_file():
            with _readonly(cache_path) as inventory:
                required = {row[0] for row in inventory.execute("""SELECT t.table_id FROM tables t
                    JOIN assets a ON a.asset_id=t.asset_id LEFT JOIN linked_tables l ON l.table_id=t.table_id
                    LEFT JOIN journal_tables j ON j.table_id=t.table_id
                    WHERE a.state!='non_data_reference' AND (NOT COALESCE(l.reference,0) OR COALESCE(j.complete,0) OR COALESCE(l.complete,0))""")}
                missing = len(required - mapped)
        for payload, alternate in index.execute("""SELECT payload,0 FROM tables
                UNION ALL SELECT payload,1 FROM alternate_namespaces"""):
            locator = json.loads(payload)
            manifest_path = _inside(work, locator["table_manifest"])
            if _signature(manifest_path) != locator["manifest_signature"]:
                bad_members += 1
            elif locator.get("lineage_level") == "input_tables_and_transformation":
                try:
                    problem = _transformation_issue(manifest_path)
                except (ValueError, KeyError, OSError, TypeError, AttributeError) as error:
                    problem = "unreadable transformation metadata (" + type(error).__name__ + ")"
                if problem:
                    transformation_issues += 1
                    if transformation_issues <= 5:
                        issues.append(f"Transformation {locator['table_id']}: {problem}")
            for member in locator["data_files"]:
                path = _inside(work, member["path"]) if member.get("path") else Path(member["external_path"])
                if not path.is_file() or path.stat().st_size != member["size_bytes"]:
                    bad_members += 1
            document_row = index.execute("SELECT payload FROM documents WHERE source_document_id=?", (locator["source_document_id"],)).fetchone()
            artifact = json.loads(document_row[0])["artifact"] if document_row else {}
            if not any(artifact.get(key) for key in ("path", "source_path", "evidence_reference", "member_path")):
                missing_locations += 1
            # Failed reads must not trigger a scan of every other table in a root.
            root = locator["output_root"]
            paired = alternate or locator["receipt_kind"] == "verified_lehd_relink"
            if (paired or root not in attempted) and locator["row_count"]:
                attempted.add(root)
                try:
                    _verify_native_sample(interface, locator, alternate)
                    samples += 1
                    demonstrated.add(root)
                except Exception as error:
                    # Arrow codecs can raise backend-specific exceptions. Never
                    # include decoded field values in the verification receipt.
                    issues.append(f"Native Parquet read or trace failed for {locator['table_id']} "
                                  f"({root}, {type(error).__name__})")
    if missing:
        issues.append(f"{missing} required native tables lack companion row locators")
    if bad_members:
        issues.append(f"{bad_members} retained metadata/Parquet members are missing or changed")
    if missing_locations:
        issues.append(f"{missing_locations} native tables lack a recorded source-document location")
    report = {"state": "master_ready" if not issues else "incomplete", "verified_utc": _utc_now(),
              "scope": "private_master_parquet_and_source_documents", "input_revision": result["input_revision"],
              "manifest": result["manifest"], "counts": result["counts"], "file_coverage": files,
              "missing_table_locators": missing, "unavailable_members": bad_members,
              "native_trace_roots_demonstrated": len(demonstrated), "issues": list(dict.fromkeys(issues)),
              "native_parquet_samples_read": samples, "incomplete_transformation_links": transformation_issues,
              "method": "Receipts, census IDs, document joins, declared transformation links and member sizes. One projected row per nonempty root and both namespaces of each retained pair, with record and field traces. No full payload rehash.",
              "public_release_ready": False, "originals_package_assembled": False}
    _write_json(work / "master-product-verification.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--verify", action="store_true", help="Check private master/data-document readiness separately from public release")
    args = parser.parse_args(argv)
    result = verify_master_product(args.work) if args.verify else build_source_document_map(args.work)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if not args.verify or result["state"] == "master_ready" else 1


if __name__ == "__main__":
    raise SystemExit(main())
