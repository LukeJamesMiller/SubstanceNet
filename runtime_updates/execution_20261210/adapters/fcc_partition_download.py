#!/usr/bin/env python3
"""Collect the uncollected FCC remainder through resumable, disjoint jobs."""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal, InvalidOperation, ROUND_FLOOR
import fcntl
import gzip
import json
import math
import os
from pathlib import Path
import re
import shutil
from urllib.parse import urlencode

import fcc_paged_download as legacy


VERSION = "2026-12-fcc-partitions-1"
PARTITION_WIDTH = 200_000
MAX_PARTITIONS = 512
DEFAULT_PAGE_BUDGET = 5


def _directory(args):
    return Path(args.workspace) / "api-pages-v1"


def _canonical_digest(document):
    return legacy.payload_sha256(json.dumps(document, sort_keys=True, separators=(",", ":")).encode())


def _plan_digest(plan):
    return _canonical_digest({key: value for key, value in plan.items() if key != "plan_sha256"})


def _decimal(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError("FCC numeric partition boundary is invalid") from None
    if not number.is_finite():
        raise ValueError("FCC numeric partition boundary is not finite")
    return number


def _number_text(value):
    return format(_decimal(value), "f")


def _count(value, label):
    if not str(value).isdecimal():
        raise ValueError("FCC " + label + " is not a nonnegative record count")
    return int(value)


def _quoted(value):
    if not isinstance(value, str) or len(value) > 200 or any(ord(character) < 32 for character in value):
        raise ValueError("FCC partition text value is invalid")
    return "'" + value.replace("'", "''") + "'"


def _prefix_predicate(cursor):
    return ":id > " + _quoted(cursor) if cursor is not None else None


def _where(*predicates):
    return " AND ".join("(" + predicate + ")" for predicate in predicates if predicate)


def _client(directory, root):
    # Every partition retains the same host cooldown and per-edition spacing.
    # Network requests overlap; only the request-start metadata is locked.
    return legacy.RequestClient(directory,
        cooldown_path=root.parent.parent / "fcc-api-cooldown.json",
        pacing_path=root / "request-pacing.json")


def _query(client, dataset_id, key, query):
    address = legacy.api_address(dataset_id) + "?" + urlencode(query)
    body, receipt = client.request(address, key, max_bytes=2_000_000)
    result = json.loads(legacy.decoded_response(body, receipt, maximum=4_000_000))
    legacy.save_json(client.directory / (key + ".receipt.json"),
                     dict(receipt, source_address=address, response=result))
    return result


def _validate_legacy_state(state, release):
    if (not isinstance(state, dict) or state.get("version") != legacy.VERSION
            or state.get("dataset_id") != release["id"]
            or state.get("source_address") != legacy.api_address(release["id"])
            or state.get("observation_date") != release["observation_date"]
            or state.get("bulk_export_address") != release["bulk_csv"]
            or type(state.get("expected_rows")) is not int or state["expected_rows"] <= 0
            or type(state.get("page_size")) is not int or not 1 <= state["page_size"] <= legacy.PAGE_SIZE):
        raise ValueError("FCC legacy acquisition does not match the selected source")


def _adopt_prefix(directory, state):
    cursor, boundaries = legacy._saved_pages(directory, state)
    class SavedReceiptOnly:
        def request(self, *_args, **_kwargs):
            raise ValueError("FCC prefix recovery cannot make a new data request")
    # A page is committed before its state checkpoint. Recover that completed
    # receipt before freezing the prefix, without reading the payload again.
    while state["rows"] < state["expected_rows"]:
        index = len(state["pages"]) + 1
        receipt = directory / f"pages/page-{index:06d}.json.receipt.json"
        if not receipt.is_file():
            break
        page = legacy._page_record(directory, state, index, cursor, SavedReceiptOnly())
        if (type(page.get("rows")) is not int or not 0 < page["rows"] <= state["page_size"]
                or state["rows"] + page["rows"] > state["expected_rows"]
                or not page.get("end_cursor") or page["end_cursor"] in boundaries
                or page.get("first_cursor") in boundaries):
            raise ValueError("FCC recovered prefix page conflicts with its completed neighbors")
        state["pages"].append(page)
        state["rows"] += page["rows"]
        state["updated_utc"] = legacy.now()
        legacy.save_json(directory / "state.json", state)
        cursor = page["end_cursor"]
        boundaries.add(cursor)
    return cursor


def _numeric_partitions(summary):
    rows = _count(summary.get("rows"), "remaining total")
    nonnull = _count(summary.get("nonnull"), "numeric total")
    if nonnull > rows:
        raise ValueError("FCC numeric total exceeds its remaining record total")
    partitions = []
    if nonnull:
        minimum, maximum = _decimal(summary.get("minimum")), _decimal(summary.get("maximum"))
        if minimum > maximum:
            raise ValueError("FCC numeric partition bounds are reversed")
        width = Decimal(PARTITION_WIDTH)
        available = MAX_PARTITIONS - (nonnull < rows)
        while True:
            lower = (minimum / width).to_integral_value(rounding=ROUND_FLOOR) * width
            upper = ((maximum / width).to_integral_value(rounding=ROUND_FLOOR) + 1) * width
            count = int((upper - lower) / width)
            if count <= available:
                break
            width *= math.ceil(count / available)
        for index in range(count):
            start, end = lower + index * width, lower + (index + 1) * width
            partitions.append(dict(kind="numeric", field="logrecno", lower=_number_text(start),
                upper=_number_text(end), expected_rows=None,
                predicate=f"logrecno >= {_number_text(start)} AND logrecno < {_number_text(end)}"))
    if nonnull < rows:
        partitions.append(dict(kind="null", field="logrecno", expected_rows=rows - nonnull,
                               predicate="logrecno IS NULL"))
    return partitions


def _state_partitions(groups, expected_rows):
    if not isinstance(groups, list) or len(groups) > MAX_PARTITIONS:
        raise ValueError("FCC state grouping exceeds the bounded partition plan")
    partitions, values, rows = [], set(), 0
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError("FCC state grouping is invalid")
        value = group.get("partition_value")
        if value is not None and not isinstance(value, str):
            raise ValueError("FCC state grouping returned a non-text state")
        if value in values:
            raise ValueError("FCC state grouping repeated a partition")
        values.add(value)
        count = _count(group.get("row_count"), "state partition total")
        if count <= 0:
            raise ValueError("FCC state grouping returned an empty group")
        rows += count
        partitions.append(dict(kind="null" if value is None else "state", field="stateabbr",
            value=value, expected_rows=count,
            predicate="stateabbr IS NULL" if value is None else "stateabbr = " + _quoted(value)))
    if expected_rows is not None and rows != expected_rows:
        raise ValueError("FCC state partitions do not cover the remaining source records")
    partitions.sort(key=lambda partition: (partition.get("value") is None, partition.get("value") or ""))
    return partitions, rows


def _read_plan(directory, release):
    plan = legacy.read_json(directory / "partition-plan.json")
    if (not isinstance(plan, dict) or plan.get("version") != VERSION
            or plan.get("dataset_id") != release["id"]
            or plan.get("source_address") != legacy.api_address(release["id"])
            or plan.get("bulk_export_address") != release["bulk_csv"]
            or plan.get("observation_date") != release["observation_date"]
            or plan.get("plan_sha256") != _plan_digest(plan)):
        raise ValueError("FCC immutable partition plan is missing or changed")
    return plan


def seed_partition_plan(args, release):
    """Freeze completed pages and plan only the remaining records once."""
    directory = _directory(args)
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "partition-plan.json").is_file():
        return _read_plan(directory, release)
    state = legacy.read_json(directory / "state.json")
    cursor = None
    if state:
        _validate_legacy_state(state, release)
        cursor = _adopt_prefix(directory, state)
        if state.get("status") == "complete":
            if state["rows"] != state["expected_rows"] or not state.get("ended_utc"):
                raise ValueError("FCC complete sequential acquisition has an incomplete row count")
            return dict(version=VERSION, dataset_id=release["id"], status="complete",
                        legacy_complete=True, partitions=[])
    client = _client(directory, directory)
    _, profile_body, profile_receipt, fields, columns, identity = legacy._fetch_profile(
        client, release["id"], "metadata-partition-start")
    if any(not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", field) for field in fields):
        raise ValueError("FCC field identifier cannot be selected explicitly")
    if release.get("column_ids") is not None and fields != release["column_ids"]:
        raise ValueError("FCC source fields differ from the selected historical inventory")
    if state and (state.get("metadata_identity") != identity or state.get("fields") != fields):
        raise ValueError("FCC source data or schema changed before partition migration")
    prefix_rows = state["rows"] if state else 0
    expected_remainder = state["expected_rows"] - prefix_rows if state else None
    prefix = _prefix_predicate(cursor)
    numeric = any(column.get("fieldName") == "logrecno" and column.get("dataTypeName") == "number"
                  for column in columns)
    if expected_remainder == 0:
        partitions, remaining, discovery = [], 0, {"rows": "0"}
    elif numeric:
        query = {"$select": "count(*) as rows,count(logrecno) as nonnull,min(logrecno) as minimum,max(logrecno) as maximum",
                 "$limit": "1"}
        if prefix:
            query["$where"] = prefix
        result = _query(client, release["id"], "partition-discovery", query)
        if not isinstance(result, list) or len(result) != 1 or not isinstance(result[0], dict):
            raise ValueError("FCC numeric partition discovery returned an invalid aggregate")
        discovery = result[0]
        remaining = _count(discovery.get("rows"), "remaining total")
        partitions = _numeric_partitions(discovery)
    else:
        query = {"$select": "stateabbr as partition_value,count(*) as row_count",
                 "$group": "stateabbr", "$limit": str(MAX_PARTITIONS + 1)}
        if prefix:
            query["$where"] = prefix
        discovery = _query(client, release["id"], "partition-discovery", query)
        partitions, remaining = _state_partitions(discovery, expected_remainder)
    if expected_remainder is not None and remaining != expected_remainder:
        raise ValueError("FCC remainder count differs from the frozen completed prefix")
    if state is None:
        if remaining <= 0:
            raise ValueError("FCC API source has no records to collect")
        (directory / "publisher-metadata.json").write_bytes(profile_body)
        legacy.save_json(directory / "publisher-metadata.receipt.json", profile_receipt)
        state = dict(version=legacy.VERSION, status="collecting", dataset_id=release["id"],
            source_address=legacy.api_address(release["id"]), bulk_export_address=release["bulk_csv"],
            observation_date=release["observation_date"], title=release["title"],
            metadata_identity=identity, fields=fields, columns=columns, expected_rows=remaining,
            rows=0, page_size=legacy.PAGE_SIZE, pages=[], started_utc=legacy.now(),
            representation="publisher API JSON response pages",
            pagination={"order": ":id ASC", "next_page": ":id > previous end_cursor",
                        "cursor_interpretation": "opaque Socrata row_identifier; server comparison"})
        legacy.save_json(directory / "state.json", state)
    for index, partition in enumerate(partitions, 1):
        partition["id"] = f"p{index:04d}"
    prefix_bytes = sum(page["bytes"] for page in state["pages"])
    # Do this once during migration, not once for every five-page job.
    workspace_bytes = sum(path.stat().st_size for path in Path(args.workspace).rglob("*") if path.is_file())
    plan = dict(version=VERSION, status="partitioned", dataset_id=release["id"],
        source_address=legacy.api_address(release["id"]), bulk_export_address=release["bulk_csv"],
        observation_date=release["observation_date"], title=release["title"],
        metadata_identity=identity, fields=fields, columns=columns, page_size=state["page_size"],
        expected_rows=state["expected_rows"], prefix_rows=prefix_rows, prefix_cursor=cursor,
        prefix_pages=state["pages"], prefix_sha256=_canonical_digest(state["pages"]),
        prefix_bytes=prefix_bytes, workspace_overhead_bytes=max(0, workspace_bytes - prefix_bytes),
        partitions=partitions, discovery=discovery, started_utc=state["started_utc"],
        planned_utc=legacy.now(), strategy="logrecno ranges" if numeric else "exact publisher state groups")
    plan["plan_sha256"] = _plan_digest(plan)
    legacy.save_json(directory / "partition-plan.json", plan)
    print(f"FCC {release['id']}: retained {prefix_rows:,} rows; planned {len(partitions)} remaining jobs", flush=True)
    return plan


def _partition(plan, identifier):
    if not re.fullmatch(r"p[0-9]{4}", identifier):
        raise ValueError("FCC partition identifier is invalid")
    matches = [partition for partition in plan["partitions"] if partition["id"] == identifier]
    if len(matches) != 1:
        raise ValueError("FCC partition is missing or ambiguous in its immutable plan")
    return matches[0]


def _page_address(plan, partition, cursor):
    query = {"$select": ":id," + ",".join(plan["fields"]), "$order": ":id ASC",
             "$limit": str(plan["page_size"]),
             "$where": _where(_prefix_predicate(plan["prefix_cursor"]), partition["predicate"],
                              _prefix_predicate(cursor))}
    return plan["source_address"] + "?" + urlencode(query)


def _validate_partition_rows(body, plan, partition, cursor):
    rows = json.loads(body)
    quality = {"nonstandard_block_rows": 0, "nonstandard_state_rows": 0}
    if rows == []:
        return (0, None, None), quality
    result = legacy.validate_page(body, plan["fields"], cursor, plan["page_size"],
                                  rows=rows, validate_geography=False)
    for row in rows:
        if not isinstance(row.get("blockcode"), str) or not re.fullmatch(r"[0-9]{15}", row["blockcode"]):
            quality["nonstandard_block_rows"] += 1
        if not isinstance(row.get("stateabbr"), str) or not re.fullmatch(r"[A-Z]{2}", row["stateabbr"]):
            quality["nonstandard_state_rows"] += 1
        value = row.get(partition["field"])
        if partition["kind"] == "numeric":
            if value is None or not _decimal(partition["lower"]) <= _decimal(value) < _decimal(partition["upper"]):
                raise ValueError("FCC response contains a row outside its numeric partition")
        elif partition["kind"] == "null":
            if value is not None:
                raise ValueError("FCC response contains a row outside its null partition")
        elif value != partition["value"]:
            raise ValueError("FCC response contains a row outside its state partition")
    return result, quality


def _new_partition_state(plan, partition):
    return dict(version=VERSION, status="collecting", plan_sha256=plan["plan_sha256"],
        partition_id=partition["id"], metadata_identity=plan["metadata_identity"], rows=0, pages=[],
        started_utc=legacy.now(), expected_rows=partition["expected_rows"])


def _validate_partition_checkpoint(directory, plan, partition, state):
    if (not isinstance(state, dict) or state.get("version") != VERSION
            or state.get("plan_sha256") != plan["plan_sha256"]
            or state.get("partition_id") != partition["id"]
            or state.get("metadata_identity") != plan["metadata_identity"]
            or state.get("expected_rows") != partition["expected_rows"]
            or not isinstance(state.get("pages"), list)):
        raise ValueError("FCC partition checkpoint differs from its immutable plan")
    cursor, boundaries, rows, stored_bytes = None, set(), 0, 0
    for index, page in enumerate(state["pages"], 1):
        _validate_page_receipt(directory, plan, partition, page, index, cursor)
        if page["rows"] == 0 or page["end_cursor"] in boundaries or page.get("first_cursor") in boundaries:
            raise ValueError("FCC partition repeats a completed page boundary")
        cursor = page["end_cursor"]
        boundaries.add(cursor)
        rows += page["rows"]
        stored_bytes += page["bytes"]
    if rows != state.get("rows") or rows > plan["expected_rows"] - plan["prefix_rows"]:
        raise ValueError("FCC partition checkpoint has an invalid record total")
    if partition["expected_rows"] is not None and rows > partition["expected_rows"]:
        raise ValueError("FCC partition exceeds its planned record count")
    if state.get("status") == "complete":
        terminal = state.get("terminal")
        if not isinstance(terminal, dict) or not state.get("ended_utc"):
            raise ValueError("FCC complete partition lacks its terminal response receipt")
        terminal_index = len(state["pages"]) if terminal.get("rows") else len(state["pages"]) + 1
        terminal_cursor = state["pages"][-1]["start_cursor"] if terminal.get("rows") else cursor
        _validate_page_receipt(directory, plan, partition, terminal, terminal_index, terminal_cursor)
        if terminal["rows"] >= plan["page_size"]:
            raise ValueError("FCC partition terminal response is not exhausted")
        if partition["expected_rows"] is not None and rows != partition["expected_rows"]:
            raise ValueError("FCC partition completed below its planned record count")
    return cursor, boundaries, stored_bytes


def _validate_page_receipt(directory, plan, partition, page, index, cursor):
    name = f"pages/page-{index:06d}.json.gz"
    path = directory / name
    if (not isinstance(page, dict) or page.get("file") != name
            or page.get("source_address") != _page_address(plan, partition, cursor)
            or page.get("start_cursor") != cursor or page.get("plan_sha256") != plan["plan_sha256"]
            or page.get("metadata_identity") != plan["metadata_identity"]
            or type(page.get("rows")) is not int or not 0 <= page["rows"] <= plan["page_size"]
            or not path.is_file() or path.is_symlink() or path.stat().st_size != page.get("bytes")
            or any(not re.fullmatch(r"[0-9a-f]{64}", str(page.get(key, "")))
                   for key in ("sha256", "decoded_sha256"))):
        raise ValueError("FCC saved partition page differs from its query, plan, or file receipt")
    if page["rows"] and (not isinstance(page.get("first_cursor"), str) or not page["first_cursor"]
                         or not isinstance(page.get("end_cursor"), str) or not page["end_cursor"]):
        raise ValueError("FCC saved partition page lacks its row boundaries")


@contextmanager
def _storage_lock(directory):
    descriptor = os.open(directory / "partition-storage.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def _storage_update(directory, plan, identifier, stored_bytes, reserve=False):
    """Account for concurrent pages and final bundles through a small ledger."""
    with _storage_lock(directory):
        path = directory / "partition-storage.json"
        ledger = legacy.read_json(path, {"plan_sha256": plan["plan_sha256"], "partitions": {}, "reservations": {}})
        if ledger.get("plan_sha256") != plan["plan_sha256"]:
            raise ValueError("FCC storage ledger belongs to a different partition plan")
        ledger["partitions"][identifier] = stored_bytes
        reservations = ledger["reservations"]
        reservations.pop(identifier, None)
        for owner, reservation in list(reservations.items()):
            try:
                os.kill(reservation["pid"], 0)
            except ProcessLookupError:
                reservations.pop(owner)
        completed = plan["prefix_bytes"] + sum(ledger["partitions"].values())
        outstanding = sum(reservation["bytes"] for reservation in reservations.values())
        if reserve:
            if plan["workspace_overhead_bytes"] + 2 * (completed + outstanding + legacy.MAX_RESPONSE_BYTES) > legacy.WORKSPACE_LIMIT_BYTES:
                raise legacy.FCCPageTransportHold("FCC partition workspace reserve reached; completed pages retained")
            if shutil.disk_usage(directory).free < legacy.FREE_RESERVE_BYTES + completed + outstanding + 2 * legacy.MAX_RESPONSE_BYTES:
                raise legacy.FCCPageTransportHold("FCC partition free-space reserve reached; completed pages retained")
            reservations[identifier] = {"pid": os.getpid(), "bytes": legacy.MAX_RESPONSE_BYTES}
        legacy.save_json(path, ledger)


def _get_page(directory, root, plan, partition, state, cursor, client):
    index = len(state["pages"]) + 1
    path = directory / f"pages/page-{index:06d}.json.gz"
    receipt_path = path.with_suffix(".receipt.json")
    cached = legacy.read_json(receipt_path)
    if cached:
        _validate_page_receipt(directory, plan, partition, cached, index, cursor)
        return cached
    stored_bytes = sum(page["bytes"] for page in state["pages"])
    _storage_update(root, plan, partition["id"], stored_bytes, reserve=True)
    result = {}
    def validate(decoded):
        result["counts"], result["quality"] = _validate_partition_rows(decoded, plan, partition, cursor)
        result["decoded_sha256"] = legacy.payload_sha256(decoded)
    address = _page_address(plan, partition, cursor)
    body, response = client.request(address, f"page-{index:06d}", response_validator=validate)
    rows, first, last = result["counts"]
    if state["rows"] + rows > plan["expected_rows"] - plan["prefix_rows"]:
        raise ValueError("FCC partition response exceeds the remaining source record total")
    if partition["expected_rows"] is not None and state["rows"] + rows > partition["expected_rows"]:
        raise ValueError("FCC partition response exceeds its planned record total")
    stored = body if response.get("content_encoding") == "gzip" else gzip.compress(body, mtime=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".part")
    temporary.write_bytes(stored)
    os.replace(temporary, path)
    page = dict(file=path.relative_to(directory).as_posix(), source_address=address, rows=rows, bytes=len(stored),
        sha256=legacy.payload_sha256(stored), decoded_sha256=result["decoded_sha256"],
        start_cursor=cursor, first_cursor=first, end_cursor=last, response=response,
        metadata_identity=plan["metadata_identity"], plan_sha256=plan["plan_sha256"],
        storage_encoding="gzip", representation="publisher API JSON response page", geography_quality=result["quality"])
    legacy.save_json(receipt_path, page)
    return page


def download_partition(args, release, partition_id, page_budget=DEFAULT_PAGE_BUDGET):
    """Collect at most page_budget responses; False cooperatively yields work."""
    if type(page_budget) is not int or not 1 <= page_budget <= 100:
        raise ValueError("FCC partition page budget must be between 1 and 100")
    root = _directory(args)
    plan = _read_plan(root, release)
    partition = _partition(plan, partition_id)
    directory = root / "partitions" / partition_id
    directory.mkdir(parents=True, exist_ok=True)
    state = legacy.read_json(directory / "state.json") or _new_partition_state(plan, partition)
    cursor, boundaries, stored_bytes = _validate_partition_checkpoint(directory, plan, partition, state)
    _storage_update(root, plan, partition_id, stored_bytes)
    if state["status"] == "complete":
        if not (directory / "complete.json").is_file():
            legacy.save_json(directory / "complete.json", state)
        return True
    client = _client(directory, root)
    try:
        for _ in range(page_budget):
            page = _get_page(directory, root, plan, partition, state, cursor, client)
            if page["rows"]:
                if page["end_cursor"] in boundaries or page.get("first_cursor") in boundaries:
                    raise ValueError("FCC partition repeated a previous page boundary")
                state["pages"].append(page)
                state["rows"] += page["rows"]
                stored_bytes += page["bytes"]
                cursor = page["end_cursor"]
                boundaries.add(cursor)
            if page["rows"] < plan["page_size"]:
                if partition["expected_rows"] is not None and state["rows"] != partition["expected_rows"]:
                    raise ValueError("FCC exhausted partition differs from its expected record count")
                state.update(status="complete", terminal=page, ended_utc=legacy.now())
            state["updated_utc"] = legacy.now()
            legacy.save_json(directory / "state.json", state)
            _storage_update(root, plan, partition_id, stored_bytes)
            print(f"FCC {release['id']} {partition_id}: {state['rows']:,} rows; "
                  f"{len(state['pages'])} saved pages; {state['status']}", flush=True)
            if state["status"] == "complete":
                legacy.save_json(directory / "complete.json", state)
                return True
        return False
    finally:
        _storage_update(root, plan, partition_id, stored_bytes)


def finalize_partition_manifest(args, release):
    """Combine receipt indexes and perform one edition-level completion check."""
    directory = _directory(args)
    legacy_state = legacy.read_json(directory / "state.json")
    if not (directory / "partition-plan.json").exists():
        _validate_legacy_state(legacy_state, release)
        legacy._saved_pages(directory, legacy_state)
        if legacy_state.get("status") != "complete" or legacy_state["rows"] != legacy_state["expected_rows"]:
            raise ValueError("FCC source has neither a completed acquisition nor a partition plan")
        return directory, legacy_state
    plan = _read_plan(directory, release)
    finished = legacy.read_json(directory / "partition-complete.json")
    if finished:
        if (finished.get("status") != "complete" or finished.get("partition_plan_sha256") != plan["plan_sha256"]
                or finished.get("rows") != plan["expected_rows"]):
            raise ValueError("FCC completed partition manifest differs from its immutable plan")
        return directory, finished
    _validate_legacy_state(legacy_state, release)
    legacy._saved_pages(directory, legacy_state)
    if (_canonical_digest(legacy_state["pages"]) != plan["prefix_sha256"]
            or legacy_state["rows"] != plan["prefix_rows"]
            or legacy_state["metadata_identity"] != plan["metadata_identity"]):
        raise ValueError("FCC sequential prefix changed after partition planning")
    pages = list(plan["prefix_pages"])
    partition_receipts = []
    for partition in plan["partitions"]:
        partition_directory = directory / "partitions" / partition["id"]
        state = legacy.read_json(partition_directory / "state.json")
        _validate_partition_checkpoint(partition_directory, plan, partition, state)
        if state.get("status") != "complete":
            raise ValueError("FCC source cannot finalize before every partition completes")
        pages.extend(dict(page, file=f"partitions/{partition['id']}/" + page["file"]) for page in state["pages"])
        partition_receipts.append(dict(partition, rows=state["rows"], pages=len(state["pages"]),
            terminal=state["terminal"], ended_utc=state["ended_utc"]))
    rows = sum(page["rows"] for page in pages)
    if rows != plan["expected_rows"]:
        raise ValueError("FCC complete partitions do not match the original source count")
    client = _client(directory, directory)
    _, _, _, _, _, final_identity = legacy._fetch_profile(client, release["id"], "metadata-partition-finish")
    if final_identity != plan["metadata_identity"]:
        raise ValueError("FCC source data or schema changed before partition acquisition completed")
    count = _query(client, release["id"], "record-count-partition-finish",
                   {"$select": "count(*) as rows", "$limit": "1"})
    if not isinstance(count, list) or len(count) != 1 or _count(count[0].get("rows"), "final total") != rows:
        raise ValueError("FCC final source count differs from completed partitions")
    manifest = {key: plan[key] for key in ("dataset_id", "source_address", "bulk_export_address",
        "observation_date", "title", "metadata_identity", "fields", "columns", "expected_rows",
        "started_utc", "page_size")}
    manifest.update(version=legacy.VERSION, partition_version=VERSION, status="complete", rows=rows,
        pages=pages, ended_utc=legacy.now(), final_count=rows,
        representation="publisher API JSON response pages", partition_plan_sha256=plan["plan_sha256"],
        prefix={"rows": plan["prefix_rows"], "end_cursor": plan["prefix_cursor"], "pages": len(plan["prefix_pages"])},
        partitions=partition_receipts,
        pagination={"order": ":id ASC within each disjoint partition",
                    "prefix_exclusion": _prefix_predicate(plan["prefix_cursor"]),
                    "cursor_interpretation": "opaque Socrata row_identifier; server comparison"})
    legacy.save_json(directory / "partition-complete.json", manifest)
    return directory, manifest
