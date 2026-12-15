# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:47:15.685007+00:00

**File processing:** ~98.39% (34448/35010); measured 2026-12-15T23:43:34.865345+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $41.69 / $100 run; $100.22 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:42:15.013644+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,448 | +30 | 2026-12-15T23:43:34.865345+00:00 |
| Pending source files | 118 | +0 | 2026-12-15T23:43:34.865345+00:00 |
| Partial source files | 218 | +0 | 2026-12-15T23:43:34.865345+00:00 |
| Blocked source files | 226 | -30 | 2026-12-15T23:43:34.865345+00:00 |
| File coverage | 98.39% | +0.0857 pp | 2026-12-15T23:43:34.865345+00:00 |
| Validated batch tables | 99,778 | +835 | 2026-12-15T23:47:09.244722+00:00 |
| Output records | 8,863,209,293 | +6,740,669 | 2026-12-15T23:47:09.244722+00:00 |
| Accounted Parquet bytes | 84.73 GiB | +0.43 GiB | 2026-12-15T23:47:09.244722+00:00 |
| Failed batch tables | 500 | -7 | 2026-12-15T23:47:09.244722+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:47:09.244722+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-15T23:47:09.244722+00:00 |
| Active repair agents | 3 | +1 | 2026-12-15T23:47:15.712822+00:00 |
| Returned repairs | 0 | -1 | 2026-12-15T23:47:15.712822+00:00 |
| Primary free space | 63.47 GiB | -0.81 GiB | 2026-12-15T23:47:15.685007+00:00 |
| Data-volume free space | 2.87 GiB | -1.19 GiB | 2026-12-15T23:47:15.685007+00:00 |
| Run charges | $41.6883 | +$2.4299 | 2026-12-15T23:47:15.693568+00:00 |
| Project charges | $100.2188 | +$2.4299 | 2026-12-15T23:47:15.693568+00:00 |
| Pending reservations | $1.0017 | +$0.6630 | 2026-12-15T23:47:15.693568+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34448,
      "partial": 218,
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
    "completed_percent": 98.39,
    "as_of": "2026-12-15T23:43:34.865345+00:00",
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
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 3080155136,
    "available_bytes": 6421250048
  },
  "worker_checkpoint_utc": "2026-12-15T23:47:09.244722+00:00",
  "spending": {
    "run_usd": 41.6883301,
    "project_usd": 100.2188081,
    "project_pending_reservations_usd": 1.001695
  }
}
```
