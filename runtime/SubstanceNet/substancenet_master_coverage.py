"""Approximate file processing coverage from retained census and receipt metadata.

The census asset ID is the unit, not a batch attempt, table, content hash or byte.
Only exact table IDs connect outputs to assets. This module never opens original
inputs or Parquet and never treats physical completion as release readiness.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import time

import substancenet_master_acs_references as acs
import substancenet_master_fbi_links as fbi


SCHEMA_VERSION = 1
REFERENCE_ROLES = {"metadata", "documentation", "transport_part", "working_artifact"}
REFERENCE_STATES = {"archive_metadata_reference", "request_metadata_reference", "non_data_reference",
                    "variable_dictionary_reference"}
# Invalidate only the reconciliation projection when its interpretation changes.
DIRECT_LINK_RULESET = 2
# Keep the same canonical job scope as the active controller. Rebuild only
# this projection when upgrading an existing file coverage database.
JOURNAL_RULESET = 2
CANONICAL_JOB = "family NOT LIKE '%-private-pilot' AND family NOT LIKE '%-private-unresolved'"
SCOPE = "frozen_census_file_processing"


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


def _signature(path, *, database=False):
    def one(target):
        try:
            item = target.stat()
            return [item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns]
        except FileNotFoundError:
            return None
    return {"file": one(path), "wal": one(Path(str(path) + "-wal"))} if database else one(path)


@contextmanager
def _readonly(path):
    connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5)
    try:
        connection.execute("PRAGMA query_only=ON")
        connection.execute("BEGIN")
        yield connection
    finally:
        connection.close()


def _metadata(connection, key, default=None):
    row = connection.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def _save_metadata(connection, key, value):
    connection.execute("INSERT OR REPLACE INTO metadata VALUES (?,?)", (key, json.dumps(value, sort_keys=True)))


def _initialize(connection):
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS assets(
            asset_id TEXT PRIMARY KEY,source_row INTEGER,role TEXT,reference_without_tables INTEGER,
            state TEXT,table_count INTEGER DEFAULT 0,required_tables INTEGER DEFAULT 0,
            completed_tables INTEGER DEFAULT 0,blocked_tables INTEGER DEFAULT 0,
            pending_tables INTEGER DEFAULT 0,no_reader_tables INTEGER DEFAULT 0,
            reference_tables INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS assets_state ON assets(state);
        CREATE TABLE IF NOT EXISTS tables(
            table_id TEXT PRIMARY KEY,asset_id TEXT,schema_complete INTEGER,identity_conflict INTEGER DEFAULT 0);
        CREATE INDEX IF NOT EXISTS tables_asset ON tables(asset_id);
        CREATE TABLE IF NOT EXISTS ambiguous_tables(table_id TEXT,asset_id TEXT,PRIMARY KEY(table_id,asset_id));
        CREATE INDEX IF NOT EXISTS ambiguous_assets ON ambiguous_tables(asset_id);
        CREATE TABLE IF NOT EXISTS journal_tables(
            table_id TEXT PRIMARY KEY,complete INTEGER,failed INTEGER,held INTEGER,adopted INTEGER);
        CREATE TABLE IF NOT EXISTS linked_tables(
            table_id TEXT PRIMARY KEY,complete INTEGER,reference INTEGER);
    """)
    version = _metadata(connection, "schema_version")
    if version is not None and version != SCHEMA_VERSION:
        raise ValueError("File coverage cache has an unsupported schema version")
    if version is None:
        _save_metadata(connection, "schema_version", SCHEMA_VERSION)
        connection.commit()


def _refresh_catalog(connection, catalog_path):
    """Project bounded metadata fields once per changed census index generation."""
    with _readonly(catalog_path) as source:
        generations = {}
        if source.execute("SELECT 1 FROM sqlite_master WHERE name='completed_catalogs'").fetchone():
            generations = {name: {"fingerprint": fingerprint, "records": count} for name, fingerprint, count in
                           source.execute("SELECT catalog,fingerprint,records FROM completed_catalogs WHERE catalog IN ('assets','tables')")}
            if set(generations) != {"assets", "tables"}:
                raise ValueError("Existing census asset/table index is still being prepared")
        connection.execute("DELETE FROM assets")
        connection.execute("DELETE FROM tables")
        connection.execute("DELETE FROM ambiguous_tables")
        counts = {"asset_records": 0, "table_records": 0, "unkeyed_asset_records": 0,
                  "unkeyed_table_records": 0, "duplicate_asset_records": 0, "duplicate_table_records": 0}
        for identity, asset, source_row, role, acquired in source.execute("""
                SELECT identity,asset_id,source_row,json_extract(payload,'$.role'),json_extract(payload,'$.acquired')
                FROM records WHERE catalog='assets' ORDER BY ordinal"""):
            counts["asset_records"] += 1
            asset = asset or identity
            if not asset:
                counts["unkeyed_asset_records"] += 1
                continue
            inserted = connection.execute("""INSERT OR IGNORE INTO assets
                (asset_id,source_row,role,reference_without_tables,state) VALUES (?,?,?,?,?)""",
                (str(asset), source_row, role, int(role in REFERENCE_ROLES or acquired == 0), "pending")).rowcount
            counts["duplicate_asset_records"] += int(not inserted)
        for identity, table, asset, complete in source.execute("""
                SELECT identity,table_id,asset_id,json_extract(payload,'$.schema_complete')
                FROM records WHERE catalog='tables' ORDER BY ordinal"""):
            counts["table_records"] += 1
            table = table or identity
            if not table:
                counts["unkeyed_table_records"] += 1
                continue
            previous = connection.execute("SELECT asset_id,identity_conflict FROM tables WHERE table_id=?", (str(table),)).fetchone()
            if previous is not None:
                counts["duplicate_table_records"] += 1
                if previous[1] or previous[0] != asset:
                    for affected_asset in (previous[0], asset):
                        if affected_asset is not None:
                            connection.execute("INSERT OR IGNORE INTO ambiguous_tables VALUES (?,?)", (str(table), affected_asset))
                    connection.execute("UPDATE tables SET asset_id=NULL,identity_conflict=1 WHERE table_id=?", (str(table),))
                continue
            connection.execute("INSERT INTO tables(table_id,asset_id,schema_complete) VALUES (?,?,?)",
                               (str(table), asset, complete if complete in (0, 1) else None))
        if not counts["asset_records"]:
            raise ValueError("Existing census index has no asset records yet")
        for name, description in generations.items():
            if description["records"] != counts["asset_records" if name == "assets" else "table_records"]:
                raise ValueError("Existing census index rows differ from its completed generation record")
    _save_metadata(connection, "catalog_counts", counts)
    _save_metadata(connection, "catalog_generations", generations)


def _replace_changed_rows(connection, table, columns, rows):
    """Apply a metadata snapshot as a delta; unchanged table/file rows are kept."""
    temporary = "next_" + table
    connection.execute("DROP TABLE IF EXISTS " + temporary)
    connection.execute(f"CREATE TEMP TABLE {temporary} AS SELECT * FROM {table} WHERE 0")
    connection.executemany(f"INSERT INTO {temporary} VALUES ({','.join('?' for _ in columns)})", rows)
    connection.execute(f"CREATE UNIQUE INDEX {temporary}_identity ON {temporary}(table_id)")
    difference = " OR ".join(f"n.{name} IS NOT o.{name}" for name in columns[1:])
    connection.execute(f"""INSERT OR IGNORE INTO changed_tables
        SELECT n.table_id FROM {temporary} n LEFT JOIN {table} o ON o.table_id=n.table_id
        WHERE o.table_id IS NULL OR {difference}""")
    connection.execute(f"""INSERT OR IGNORE INTO changed_tables
        SELECT o.table_id FROM {table} o LEFT JOIN {temporary} n ON n.table_id=o.table_id
        WHERE n.table_id IS NULL""")
    connection.execute(f"DELETE FROM {table} WHERE table_id IN (SELECT table_id FROM changed_tables)")
    connection.execute(f"INSERT INTO {table} SELECT * FROM {temporary} WHERE table_id IN (SELECT table_id FROM changed_tables)")
    connection.execute("DROP TABLE " + temporary)


def _refresh_journal(connection, journal_path):
    if not journal_path.is_file():
        _replace_changed_rows(connection, "journal_tables", ("table_id", "complete", "failed", "held", "adopted"), [])
        _save_metadata(connection, "journal_counts", {"canonical_job_rows": 0, "ignored_pilot_rows": 0})
        return
    with _readonly(journal_path) as source:
        rows = source.execute(f"""
            SELECT task_id,MAX(state='validated'),MAX(state='failed'),MAX(state='held' AND COALESCE(json_extract(payload,'$.hold_kind'),'') <> 'resource'),
                MAX(state='validated' AND (json_extract(payload,'$.association_receipt') IS NOT NULL
                    OR json_extract(payload,'$.adopted_from_family') IS NOT NULL))
            FROM jobs WHERE {CANONICAL_JOB} GROUP BY task_id
        """)
        _replace_changed_rows(connection, "journal_tables", ("table_id", "complete", "failed", "held", "adopted"), rows)
        counts = source.execute(f"""SELECT COALESCE(SUM({CANONICAL_JOB}),0),
            COALESCE(SUM(NOT ({CANONICAL_JOB})),0) FROM jobs""").fetchone()
    _save_metadata(connection, "journal_counts", dict(zip(("canonical_job_rows", "ignored_pilot_rows"), counts)))


def _fbi_links(connection, entries, references):
    """Link ZIPs to accepted parts without adding jobs or counting their rows twice."""
    from substancenet_master_fbi_bindings import BINDINGS, HELP_ID

    def covered(part):
        row = connection.execute('''SELECT t.asset_id,j.complete FROM tables t JOIN assets a USING(asset_id)
            LEFT JOIN journal_tables j USING(table_id)
            WHERE t.table_id=? AND a.source_row=46 AND NOT t.identity_conflict''', (part,)).fetchone()
        return row and (row[1] == 1 or entries.get(part) == (1, 0))

    # References have already been matched to the frozen inventory and receipts.
    # Require the same targets to have coverage in this exact metadata snapshot.
    links, documents = {}, {}
    owners = {}
    for key, proof in references['tables'].items():
        for part in proof['parts']:
            owners.setdefault(part['table_id'], set()).add(key)
    for key, proof in references['tables'].items():
        asset = proof['asset_id']
        binding = BINDINGS.get(asset)
        parts = [part['table_id'] for part in proof['parts']]
        if (binding is None or binding.table_id != key or proof['source_row'] != 46
                or proof['state'] != 'retained_archive_association' or proof['rows'] != binding.rows
                or len(set(parts)) != len(parts) or len(parts) != len(binding.parts)
                or key in entries or any(part in references['tables'] or len(owners[part]) != 1
                                         or not covered(part) for part in parts)
                or connection.execute('SELECT 1 FROM journal_tables WHERE table_id=?', (key,)).fetchone()
                or not connection.execute('''SELECT 1 FROM tables t JOIN assets a USING(asset_id)
                    WHERE t.table_id=? AND t.asset_id=? AND a.source_row=46 AND t.schema_complete=1
                    AND NOT t.identity_conflict''', (key, asset)).fetchone()):
            continue
        links[key] = proof
    entries.update((key, (1, 0)) for key in links)

    # This specific archive has only layouts. Revoke the disposition if its
    # evidence disappears. Tableless assets cannot enter the per-table delta.
    if HELP_ID in references['documents']:
        result = connection.execute('''UPDATE assets SET reference_without_tables=1,state='non_data_reference'
            WHERE asset_id=? AND source_row=46 AND role='original'
            AND NOT EXISTS (SELECT 1 FROM tables WHERE asset_id=?)
            AND NOT EXISTS (SELECT 1 FROM ambiguous_tables WHERE asset_id=?)''', (HELP_ID, HELP_ID, HELP_ID))
        if result.rowcount == 1:
            documents[HELP_ID] = references['documents'][HELP_ID]
    elif HELP_ID in _metadata(connection, 'fbi_references', {}).get('documents', {}):
        connection.execute('''UPDATE assets SET reference_without_tables=0,state='blocked'
            WHERE asset_id=? AND source_row=46 AND role='original' AND state='non_data_reference'
            AND table_count=0''', (HELP_ID,))
    _save_metadata(connection, 'fbi_references', dict(tables=links, documents=documents))


def _refresh_direct_links(connection, path, occurrences=(), *, acs_refs=None, fbi_refs=None):
    entries, ignored = {}, 0
    if path.is_file():
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                record = json.loads(line)
                table = record.get("table_id")
                state = record.get("state")
                complete = (state == "candidate" and bool(record.get("output_root")) and bool(record.get("manifest"))
                            and record.get("physical_status") == "retained_output_candidate")
                reference = state in REFERENCE_STATES
                if not table or not (complete or reference):
                    ignored += 1
                    continue
                old = entries.get(str(table), (0, 0))
                entries[str(table)] = (int(complete or old[0]), int(reference or old[1]))
    if acs_refs is not None:
        for key in tuple(acs_refs['tables']):
            if (key in entries or key in occurrences or connection.execute(
                    'SELECT 1 FROM journal_tables WHERE table_id=? AND (complete OR failed OR held)',
                    (key,)).fetchone() or not connection.execute(
                    'SELECT 1 FROM tables WHERE table_id=? AND asset_id=? AND NOT identity_conflict',
                    (key, acs_refs['tables'][key]['asset_id'])).fetchone()):
                del acs_refs['tables'][key]
            else:
                entries[key] = (0, 1)
        _save_metadata(connection, 'acs_references', acs_refs)
    if fbi_refs is not None:
        _fbi_links(connection, entries, fbi_refs)
    _replace_changed_rows(connection, "linked_tables", ("table_id", "complete", "reference"),
                          ((table, *flags) for table, flags in entries.items()))
    _save_metadata(connection, "direct_link_counts", {"linked_table_ids": len(entries), "other_reconciliation_records": ignored})


_TABLE_FLAGS = """
    SELECT t.table_id,t.asset_id,
           (COALESCE(j.complete,0) OR COALESCE(l.complete,0)) AS complete,
           (COALESCE(l.reference,0) AND NOT(COALESCE(j.complete,0) OR COALESCE(l.complete,0))) AS reference,
           (COALESCE(j.failed,0) OR COALESCE(j.held,0) OR t.schema_complete=0) AS blocked,
           (t.schema_complete=0) AS no_reader,
           COALESCE(j.adopted,0) AS adopted, COALESCE(l.complete,0) AS direct
    FROM tables t LEFT JOIN journal_tables j ON j.table_id=t.table_id
                  LEFT JOIN linked_tables l ON l.table_id=t.table_id
"""


def _refresh_files(connection, *, all_assets):
    condition = "" if all_assets else "WHERE asset_id IN (SELECT t.asset_id FROM tables t JOIN changed_tables c ON c.table_id=t.table_id)"
    affected = [row[0] for row in connection.execute("SELECT asset_id FROM assets " + condition)]
    for asset in affected:
        flags = connection.execute("""SELECT COUNT(*),COALESCE(SUM(complete),0),COALESCE(SUM(reference),0),
                    COALESCE(SUM(NOT complete AND NOT reference AND blocked),0),
                    COALESCE(SUM(NOT complete AND NOT reference AND no_reader),0)
                FROM (""" + _TABLE_FLAGS + ") WHERE asset_id=?", (asset,)).fetchone()
        total, complete, reference, blocked, no_reader = flags
        ambiguous = connection.execute("SELECT COUNT(*) FROM ambiguous_tables WHERE asset_id=?", (asset,)).fetchone()[0]
        total, blocked, no_reader = total + ambiguous, blocked + ambiguous, no_reader + ambiguous
        required = total - reference
        reference_without_tables = connection.execute("SELECT reference_without_tables FROM assets WHERE asset_id=?", (asset,)).fetchone()[0]
        if (total and not required) or (not total and reference_without_tables):
            state = "non_data_reference"
        elif not total:
            state = "blocked"
        elif complete == required:
            state = "completed"
        elif complete:
            state = "partial"
        elif blocked:
            state = "blocked"
        else:
            state = "pending"
        connection.execute("""UPDATE assets SET state=?,table_count=?,required_tables=?,completed_tables=?,
            blocked_tables=?,pending_tables=?,no_reader_tables=?,reference_tables=? WHERE asset_id=?""",
            (state, total, required, complete, blocked, required - complete - blocked, no_reader, reference, asset))
    return len(affected)


def _summary(connection):
    counts = _metadata(connection, "catalog_counts", {})
    states = dict(connection.execute("SELECT state,COUNT(*) FROM assets GROUP BY state"))
    files = {key: states.get(key, 0) for key in ("completed", "partial", "pending", "blocked")}
    files["total"] = sum(files.values())
    files["non_data_references"] = states.get("non_data_reference", 0)
    files["catalog_asset_ids"] = files["total"] + files["non_data_references"]
    files["without_table_entries"] = connection.execute("SELECT COUNT(*) FROM assets WHERE table_count=0 AND state!='non_data_reference'").fetchone()[0]
    files["missing_reader_or_table_mapping"] = connection.execute("SELECT COUNT(*) FROM assets WHERE state!='non_data_reference' AND (table_count=0 OR no_reader_tables>0)").fetchone()[0]
    files["partial_with_blocked_tables"] = connection.execute("SELECT COUNT(*) FROM assets WHERE state='partial' AND blocked_tables>0").fetchone()[0]
    table_counts = connection.execute("""SELECT COUNT(*),COALESCE(SUM(complete),0),COALESCE(SUM(reference),0),
        COALESCE(SUM(NOT complete AND NOT reference AND blocked),0),COALESCE(SUM(adopted AND complete),0),
        COALESCE(SUM(direct AND complete),0) FROM (""" + _TABLE_FLAGS + ")").fetchone()
    tables = dict(zip(("catalog_table_ids", "with_output_evidence", "non_data_references", "blocked", "adopted_outputs", "direct_output_links"), table_counts))
    tables["pending"] = tables["catalog_table_ids"] - tables["with_output_evidence"] - tables["non_data_references"] - tables["blocked"]
    tables["without_matching_asset"] = connection.execute("SELECT COUNT(*) FROM tables t LEFT JOIN assets a ON a.asset_id=t.asset_id WHERE a.asset_id IS NULL").fetchone()[0]
    tables["conflicting_asset_ids"] = connection.execute("SELECT COUNT(*) FROM tables WHERE identity_conflict=1").fetchone()[0]
    tables["completed_journal_ids_outside_catalog"] = connection.execute("SELECT COUNT(*) FROM journal_tables j LEFT JOIN tables t ON t.table_id=j.table_id WHERE j.complete AND t.table_id IS NULL").fetchone()[0]
    tables["direct_link_ids_outside_catalog"] = connection.execute("SELECT COUNT(*) FROM linked_tables l LEFT JOIN tables t ON t.table_id=l.table_id WHERE t.table_id IS NULL").fetchone()[0]
    percentage = 100 * files["completed"] / files["total"] if files["total"] else None
    if percentage is not None:
        percentage = round(percentage, 2) if files["completed"] == files["total"] else min(99.99, round(percentage, 2))
    return {
        "schema_version": SCHEMA_VERSION, "state": "measured", "scope": SCOPE, "approximate": True,
        "as_of": _utc_now(), "completed_percent": percentage,
        "files": files, "tables": tables, "catalog": counts,
        "catalog_generations": _metadata(connection, "catalog_generations", {}),
        "journal": _metadata(connection, "journal_counts", {}),
        "denominator": "One source-qualified frozen census asset ID with native data tables or an acquired non-reference asset awaiting a table/reader mapping. Equal file weight; not content-deduplicated or byte-weighted.",
        "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity.",
        "fbi_reference_counts": {k:len(v) for k,v in _metadata(connection, "fbi_references", {}).items()},
        "acs_reference_counts": {k:len(v) for k,v in _metadata(connection, "acs_references", {}).items()},
        "limitations": [
            "ACS template archives, field dictionary and matched county subset remain references. They add no output credit.",
            "Approximate physical processing coverage from retained metadata; payloads and Parquet are not reopened or hashed.",
            "Partially completed files receive no completed-file credit. Files without native table mappings remain visible as blocked work.",
            "Known documentary/control/transport assets without data tables and explicit reference-only tables are listed separately from the data denominator.",
            "Final assembly, source-document linkage, provenance completeness and demonstrated read-only access remain separate milestones.",
        ],
        "evidence_paths": ["inputs/catalog.sqlite3", "parallel_batches.sqlite3", "output-reconciliation.jsonl"],
        "worklist_path": "file-coverage.sqlite3",
    }


def collect_file_coverage(work_directory, *, force=False, refresh_interval_seconds=30.0):
    """Return durable, approximate file coverage without model or network calls.

    Metadata scans run only when a source identity/mtime/WAL signature changes,
    at most once per refresh interval. Catalog projection is reused separately;
    only files affected by changed canonical outcomes are recalculated. ``force``
    bypasses the interval, not the cache. Failures retain a marked stale estimate.
    """
    work = Path(work_directory).resolve()
    catalog = work / "inputs/catalog.sqlite3"
    unavailable = {"schema_version": SCHEMA_VERSION, "state": "unavailable", "scope": SCOPE,
                   "approximate": True, "completed_percent": None, "files": {}, "tables": {},
                   "issue": "Existing census asset/table index is not available yet", "cache_state": "unavailable"}
    if not catalog.is_file():
        return unavailable
    sources = {"catalog": catalog, "journal": work / "parallel_batches.sqlite3",
               "direct_links": work / "output-reconciliation.jsonl"}
    signatures = {name: _signature(path, database=name != "direct_links") for name, path in sources.items()}
    signatures["journal"]["ruleset"] = JOURNAL_RULESET
    # A ruleset transition also invalidates the asset-only template dispositions.
    signatures["catalog"]["fbi_layout_ruleset"] = 1
    signatures["catalog"]["acs_templates"] = [1, _signature(work/"inputs/input_inventory.json")]
    signatures["direct_links"] = {"file": signatures["direct_links"], "ruleset": DIRECT_LINK_RULESET}
    cache_path = work / "file-coverage.sqlite3"
    cached = None
    lock_descriptor = os.open(work / "file-coverage.lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(lock_descriptor, fcntl.LOCK_EX)
        connection = sqlite3.connect(cache_path, timeout=5)
        os.chmod(cache_path, 0o600)
        try:
            _initialize(connection)
            cached = _metadata(connection, "summary")
            signatures["direct_links"]["acs"] = [signatures["catalog"], acs.dependencies(work, _signature)]
            signatures["direct_links"]["fbi"] = [fbi.journal_signature(work), fbi.signature(work, _signature)]
            previous = _metadata(connection, "source_signatures", {})
            if cached and signatures == previous:
                return dict(cached, cache_state="unchanged")
            now = time.time()
            last_refresh = _metadata(connection, "last_refresh", 0)
            if cached and not force and 0 <= now - last_refresh < max(0, refresh_interval_seconds):
                return dict(cached, cache_state="deferred")
            with connection:
                connection.execute("CREATE TEMP TABLE changed_tables(table_id TEXT PRIMARY KEY)")
                catalog_changed = not cached or signatures["catalog"] != previous.get("catalog")
                if catalog_changed:
                    _refresh_catalog(connection, catalog)
                if not cached or signatures["journal"] != previous.get("journal"):
                    _refresh_journal(connection, sources["journal"])
                if not cached or signatures["direct_links"] != previous.get("direct_links"):
                    refs = acs.references(work)
                    if catalog_changed:
                        connection.executemany(
                            "UPDATE assets SET reference_without_tables=1 WHERE asset_id=? AND source_row=47",
                            ((key,) for key in refs['templates']))
                    _refresh_direct_links(connection, sources["direct_links"], (), acs_refs=refs, fbi_refs=fbi.references(work))
                changed_files = _refresh_files(connection, all_assets=catalog_changed)
                result = _summary(connection)
                result.update(cache_state="refreshed", refreshed_files=changed_files)
                _save_metadata(connection, "summary", result)
                _save_metadata(connection, "source_signatures", signatures)
                _save_metadata(connection, "last_refresh", now)
            return result
        finally:
            connection.close()
    except (OSError, sqlite3.Error, ValueError) as error:
        issue = "File coverage metadata refresh failed: " + str(error)[:500]
        return dict(cached, state="stale", cache_state="retained", issue=issue) if cached else dict(unavailable, issue=issue)
    finally:
        os.close(lock_descriptor)


def census_repair_candidates(work_directory, *, include_unadmitted=False):
    """Find work absent from batch journals using the existing metadata index.

    An ordinary unadmitted table becomes an engineering candidate only after
    the broad dispatcher drains. Known missing readers and source bindings can
    be repaired while supported tables convert. No source payloads are read.
    """
    path = Path(work_directory) / "file-coverage.sqlite3"
    if not path.is_file():
        return []
    groups = {}

    def add(source_row, kind, message, *, table_id=None, asset_id=None):
        source = f"row-{source_row:02d}" if isinstance(source_row, int) else "unassigned-source"
        family = f"census-{source}-{kind}"
        group = groups.setdefault(family, {
            "family": family, "state": "held", "message": message,
            "failure_signature": message, "tables": 0, "files_without_tables": 0,
            "sample_task_id": table_id, "sample_asset_id": asset_id,
            "census_table_ids": [], "census_asset_ids": [], "original_jobs": [],
            "count_scope": "retained census metadata outside canonical batch jobs",
            "worklist": "work/file-coverage.sqlite3",
        })
        group["tables" if table_id is not None else "files_without_tables"] += 1
        for key, identity in (("census_table_ids", table_id), ("census_asset_ids", asset_id)):
            if identity is not None and identity not in group[key] and len(group[key]) < 5:
                group[key].append(identity)

    with _readonly(path) as connection:
        rows = connection.execute("""
            SELECT t.table_id,t.asset_id,a.source_row,t.schema_complete,
                   (t.identity_conflict OR a.asset_id IS NULL) AS missing_binding
            FROM tables t LEFT JOIN assets a ON a.asset_id=t.asset_id
                          LEFT JOIN journal_tables j ON j.table_id=t.table_id
                          LEFT JOIN linked_tables l ON l.table_id=t.table_id
            WHERE j.table_id IS NULL AND NOT COALESCE(l.complete,0)
                AND NOT COALESCE(l.reference,0)
                AND (t.schema_complete IS NOT 1 OR t.identity_conflict
                     OR a.asset_id IS NULL OR ?)
            ORDER BY a.source_row,t.table_id
        """, (int(include_unadmitted),))
        for table, asset, source, complete, missing_binding in rows:
            if missing_binding:
                kind, message = "source-binding", "Retained census table has an ambiguous or missing asset binding"
            elif complete != 1:
                kind, message = "reader", "Retained census table needs a usable reader/schema mapping"
            else:
                kind, message = "unadmitted", "Retained census table was not admitted by the completed broad conversion dispatcher"
            add(source, kind, message, table_id=table, asset_id=asset)
        for asset, source in connection.execute("""
                SELECT asset_id,source_row FROM assets
                WHERE table_count=0 AND NOT reference_without_tables
                ORDER BY source_row,asset_id"""):
            add(source, "table-mapping", "Retained census data file has no table mapping; use its recorded file and metadata",
                asset_id=asset)
    return list(groups.values())
