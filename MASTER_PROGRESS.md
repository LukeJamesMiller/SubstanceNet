# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:57:16.250877+00:00

**File processing:** ~98.41% (34452/35010); measured 2026-12-15T23:47:23.653507+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: working.

**Activity:** Review storage repair and stage row-47 admission within measured headroom; integrate CMS and row-56 findings when returned.

**Issue:** ValueError: substancenet_master_parallel.py: deterministic engine changed; review this compatibility edit:             active_disk_reservation = sum(entry["chunk"]["disk_bytes"] for entry in active) + sum(sh

**Budget:** $44.59 / $100 run; $103.12 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:52:15.800976+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,452 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Pending source files | 118 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Partial source files | 214 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Blocked source files | 226 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| File coverage | 98.41% | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Validated batch tables | 99,778 | not refreshed | 2026-12-15T23:47:21.722658+00:00 |
| Output records | 8,863,209,293 | not refreshed | 2026-12-15T23:47:21.722658+00:00 |
| Accounted Parquet bytes | 84.73 GiB | not refreshed | 2026-12-15T23:47:21.722658+00:00 |
| Failed batch tables | 500 | not refreshed | 2026-12-15T23:47:21.722658+00:00 |
| Held batch tables | 41 | not refreshed | 2026-12-15T23:47:21.722658+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:57:16.251019+00:00 |
| Active repair agents | 2 | +1 | 2026-12-15T23:57:16.279309+00:00 |
| Returned repairs | 1 | -2 | 2026-12-15T23:57:16.279309+00:00 |
| Primary free space | 54.12 GiB | -9.39 GiB | 2026-12-15T23:57:16.250877+00:00 |
| Data-volume free space | 10.18 GiB | +8.87 GiB | 2026-12-15T23:57:16.250877+00:00 |
| Run charges | $44.5891 | +$1.5837 | 2026-12-15T23:57:16.259672+00:00 |
| Project charges | $103.1196 | +$1.5837 | 2026-12-15T23:57:16.259672+00:00 |
| Pending reservations | $1.0257 | +$0.3623 | 2026-12-15T23:57:16.259672+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34452,
      "partial": 214,
      "pending": 118,
      "blocked": 226,
      "total": 35010,
      "non_data_references": 31595,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 143
    },
    "tables": null,
    "completed_percent": 98.41,
    "as_of": "2026-12-15T23:47:23.653507+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 90977918944,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 91605,
    "failed_tables": 500,
    "held_tables": 41,
    "known_batch_tables": 100319,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8863209293,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": null,
    "requested_workers": null,
    "throttling_reason": null,
    "resource_deferred": null,
    "disk_free_bytes": null,
    "available_bytes": null
  },
  "worker_checkpoint_utc": "2026-12-15T23:47:21.722658+00:00",
  "spending": {
    "run_usd": 44.5890811,
    "project_usd": 103.1195591,
    "project_pending_reservations_usd": 1.025655
  }
}
```
