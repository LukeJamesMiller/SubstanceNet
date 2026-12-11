#!/usr/bin/env python3
"""Run fixed FCC partition batches while retaining every existing checkpoint."""
from __future__ import annotations

from pathlib import Path
import re

import fcc_paged_download as legacy
import fcc_partition_download as partitions


VERSION = "2026-12-fcc-batches-1"
BATCHES_PER_EDITION = 5
DEFAULT_PAGE_BUDGET = 100
MAX_NEW_BYTES = 512_000_000


def build_batches(partition_plan, batches_per_edition=BATCHES_PER_EDITION):
    """Assign fixed contiguous groups without changing the source partition plan."""
    if type(batches_per_edition) is not int or not 1 <= batches_per_edition <= 5:
        raise ValueError("FCC batches per edition must be between 1 and 5")
    if partition_plan == {}:
        return []  # The seed phase has not created this edition's plan yet.
    planned = partition_plan.get("partitions")
    if not isinstance(planned, list):
        raise ValueError("FCC partition plan lacks its partition list")
    identifiers = []
    for partition in planned:
        identifier = partition.get("id") if isinstance(partition, dict) else None
        if not isinstance(identifier, str) or not re.fullmatch(r"p[0-9]{4}", identifier):
            raise ValueError("FCC partition plan contains an invalid partition identifier")
        identifiers.append(identifier)
    if len(identifiers) != len(set(identifiers)):
        raise ValueError("FCC partition plan repeats a partition identifier")
    count = min(batches_per_edition, len(identifiers))
    return [dict(id=f"b{index + 1:04d}",
                 partition_ids=identifiers[index * len(identifiers) // count:
                                           (index + 1) * len(identifiers) // count])
            for index in range(count)]


def _progress(directory):
    state = legacy.read_json(directory / "state.json", {})
    pages = state.get("pages", [])
    responses = len(pages)
    saved_bytes = sum(page["bytes"] for page in pages)
    terminal = state.get("terminal")
    if state.get("status") == "complete" and isinstance(terminal, dict) and terminal.get("rows") == 0:
        responses += 1
        saved_bytes += terminal["bytes"]
    return state, responses, saved_bytes


def download_batch(args, release, batch_id, *, page_budget=DEFAULT_PAGE_BUDGET,
                   max_new_bytes=MAX_NEW_BYTES, partition_lock):
    """Process at most 100 responses and 512 MB of growth in one process."""
    if type(page_budget) is not int or not 1 <= page_budget <= 100:
        raise ValueError("FCC batch page budget must be between 1 and 100")
    if type(max_new_bytes) is not int or max_new_bytes < 2 * legacy.MAX_RESPONSE_BYTES:
        raise ValueError("FCC batch byte allowance must fit a response and its headroom")
    root = Path(args.workspace) / "api-pages-v1"
    plan = partitions._read_plan(root, release)
    matches = [batch for batch in build_batches(plan) if batch["id"] == batch_id]
    if len(matches) != 1:
        raise ValueError("FCC batch is missing from the current partition plan")
    batch = matches[0]
    completion_path = root / "batches" / batch_id / "complete.json"
    identity = dict(version=VERSION, dataset_id=release["id"], batch_id=batch_id,
                    plan_sha256=plan["plan_sha256"], partition_ids=batch["partition_ids"])
    completion = legacy.read_json(completion_path)
    if completion:
        if completion.get("status") != "complete" or any(completion.get(key) != value for key, value in identity.items()):
            raise ValueError("FCC batch completion differs from its fixed partition membership")
        return True

    responses_used = bytes_added = completed = 0
    for partition_id in batch["partition_ids"]:
        directory = root / "partitions" / partition_id
        with partition_lock(partition_id):
            while True:
                state, previous_responses, previous_bytes = _progress(directory)
                if state.get("status") == "complete":
                    if (state.get("plan_sha256") != plan["plan_sha256"]
                            or state.get("partition_id") != partition_id
                            or state.get("metadata_identity") != plan["metadata_identity"]):
                        raise ValueError("FCC completed partition belongs to a different plan")
                    break
                # Leave one response's worth of headroom for receipts and gzip
                # overhead; the scheduler retains its existing 512 MB reserve.
                remaining_bytes = max_new_bytes - bytes_added - legacy.MAX_RESPONSE_BYTES
                allowance = min(page_budget - responses_used, remaining_bytes // legacy.MAX_RESPONSE_BYTES)
                if allowance <= 0:
                    print(f"FCC {release['id']} {batch_id}: {completed}/{len(batch['partition_ids'])} "
                          f"partitions complete; {responses_used} responses this slice; checkpoint saved", flush=True)
                    return False
                finished = partitions.download_partition(args, release, partition_id, page_budget=allowance)
                _, current_responses, current_bytes = _progress(directory)
                response_growth = current_responses - previous_responses
                byte_growth = current_bytes - previous_bytes
                if not 0 <= response_growth <= allowance or byte_growth < 0:
                    raise ValueError("FCC partition progress changed unexpectedly within its batch")
                responses_used += response_growth
                bytes_added += byte_growth
                if finished:
                    break
                if response_growth == 0:
                    raise RuntimeError("FCC partition made no progress within its batch")
        completed += 1
    legacy.save_json(completion_path, dict(identity, status="complete", ended_utc=legacy.now()))
    print(f"FCC {release['id']} {batch_id}: all {completed} partitions complete", flush=True)
    return True
