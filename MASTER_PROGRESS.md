# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T00:02:17.157440+00:00

**File processing:** ~98.41% (34452/35010); measured 2026-12-15T23:47:23.653507+00:00.

**Workers:** 8 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** ValueError: substancenet_master_parallel.py: deterministic engine changed; review this compatibility edit:             active_disk_reservation = sum(entry["chunk"]["disk_bytes"] for entry in active) + sum(sh

**Budget:** $45.95 / $100 run; $104.48 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:57:16.250877+00:00 (300.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,452 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Pending source files | 118 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Partial source files | 214 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Blocked source files | 226 | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| File coverage | 98.41% | not refreshed | 2026-12-15T23:47:23.653507+00:00 |
| Validated batch tables | 99,973 | +195 | 2026-12-16T00:02:16.543917+00:00 |
| Output records | 8,903,178,790 | +39,969,497 | 2026-12-16T00:02:16.543917+00:00 |
| Accounted Parquet bytes | 86.52 GiB | +1.79 GiB | 2026-12-16T00:02:16.543917+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T00:02:16.543917+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T00:02:16.543917+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T00:02:16.543917+00:00 |
| Active repair agents | 1 | -1 | 2026-12-16T00:02:17.264852+00:00 |
| Returned repairs | 2 | +1 | 2026-12-16T00:02:17.264852+00:00 |
| Primary free space | 53.75 GiB | -0.37 GiB | 2026-12-16T00:02:17.157440+00:00 |
| Data-volume free space | 8.29 GiB | -1.88 GiB | 2026-12-16T00:02:17.157440+00:00 |
| Run charges | $45.9519 | +$1.3628 | 2026-12-16T00:02:17.183761+00:00 |
| Project charges | $104.4823 | +$1.3628 | 2026-12-16T00:02:17.183761+00:00 |
| Pending reservations | $0.0000 | -$1.0257 | 2026-12-16T00:02:17.183761+00:00 |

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
    "bytes_written": 92902311022,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 91800,
    "failed_tables": 500,
    "held_tables": 41,
    "known_batch_tables": 100522,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8903178790,
    "reused_parquet_tables": 8173,
    "running_tables": 8,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 8913203200,
    "available_bytes": 6175531008
  },
  "worker_checkpoint_utc": "2026-12-16T00:02:16.543917+00:00",
  "spending": {
    "run_usd": 45.951864,
    "project_usd": 104.482342,
    "project_pending_reservations_usd": 0
  }
}
```
