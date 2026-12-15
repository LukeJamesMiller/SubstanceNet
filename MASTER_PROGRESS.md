# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T22:57:12.702492+00:00

**File processing:** ~96.21% (33910/35245); measured 2026-12-15T22:56:00.841854+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working.

**Activity:** Reconcile terminal receipt, refresh and exercise direct row/field lookup, then integrate independently reviewed repairs.

**Issue:** None reported

**Budget:** $19.72 / $100 run; $78.25 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:52:11.926531+00:00 (300.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,910 | +481 | 2026-12-15T22:56:00.841854+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T22:56:00.841854+00:00 |
| Partial source files | 709 | +0 | 2026-12-15T22:56:00.841854+00:00 |
| Blocked source files | 498 | -481 | 2026-12-15T22:56:00.841854+00:00 |
| File coverage | 96.21% | +1.3647 pp | 2026-12-15T22:56:00.841854+00:00 |
| Validated batch tables | 95,120 | +577 | 2026-12-15T22:55:58.265744+00:00 |
| Output records | 8,806,709,500 | +47,305 | 2026-12-15T22:55:58.265744+00:00 |
| Accounted Parquet bytes | 83.30 GiB | +0.01 GiB | 2026-12-15T22:55:58.265744+00:00 |
| Failed batch tables | 884 | -577 | 2026-12-15T22:55:58.265744+00:00 |
| Held batch tables | 89 | +0 | 2026-12-15T22:55:58.265744+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T22:57:12.702687+00:00 |
| Active repair agents | 3 | +3 | 2026-12-15T22:57:12.715431+00:00 |
| Returned repairs | 0 | -2 | 2026-12-15T22:57:12.715431+00:00 |
| Primary free space | 66.76 GiB | -0.01 GiB | 2026-12-15T22:57:12.702492+00:00 |
| Data-volume free space | 10.80 GiB | -1.16 GiB | 2026-12-15T22:57:12.702492+00:00 |
| Run charges | $19.7153 | +$1.2181 | 2026-12-15T22:57:12.708194+00:00 |
| Project charges | $78.2458 | +$1.2181 | 2026-12-15T22:57:12.708194+00:00 |
| Pending reservations | $2.1167 | +$2.1167 | 2026-12-15T22:57:12.708194+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33910,
      "partial": 709,
      "pending": 128,
      "blocked": 498,
      "total": 35245,
      "non_data_references": 31360,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 243,
      "partial_with_blocked_tables": 221
    },
    "tables": null,
    "completed_percent": 96.21,
    "as_of": "2026-12-15T22:56:00.841854+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89442008598,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 86995,
    "failed_tables": 884,
    "held_tables": 89,
    "known_batch_tables": 96093,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8806709500,
    "reused_parquet_tables": 8125,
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
  "worker_checkpoint_utc": "2026-12-15T22:55:58.265744+00:00",
  "spending": {
    "run_usd": 19.715314799999998,
    "project_usd": 78.2457928,
    "project_pending_reservations_usd": 2.116675
  }
}
```
