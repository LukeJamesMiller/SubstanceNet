# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:07:12.904333+00:00

**File processing:** ~96.32% (33916/35213); measured 2026-12-15T23:07:04.173745+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: working.

**Activity:** Review the returning LEHD, FCC and HUD JSON repairs; validate the actual unified lookup after integration.

**Issue:** None reported

**Budget:** $24.09 / $100 run; $82.62 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:02:12.739092+00:00 (300.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,916 | +6 | 2026-12-15T23:07:04.173745+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:07:04.173745+00:00 |
| Partial source files | 703 | -6 | 2026-12-15T23:07:04.173745+00:00 |
| Blocked source files | 466 | +0 | 2026-12-15T23:07:04.173745+00:00 |
| File coverage | 96.32% | +0.0170 pp | 2026-12-15T23:07:04.173745+00:00 |
| Validated batch tables | 95,390 | +267 | 2026-12-15T23:07:02.493647+00:00 |
| Output records | 8,832,989,336 | +26,270,176 | 2026-12-15T23:07:02.493647+00:00 |
| Accounted Parquet bytes | 83.67 GiB | +0.37 GiB | 2026-12-15T23:07:02.493647+00:00 |
| Failed batch tables | 662 | -219 | 2026-12-15T23:07:02.493647+00:00 |
| Held batch tables | 41 | -48 | 2026-12-15T23:07:02.493647+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:07:12.904476+00:00 |
| Active repair agents | 1 | -2 | 2026-12-15T23:07:12.917188+00:00 |
| Returned repairs | 2 | +0 | 2026-12-15T23:07:12.917188+00:00 |
| Primary free space | 66.71 GiB | -0.01 GiB | 2026-12-15T23:07:12.904333+00:00 |
| Data-volume free space | 8.87 GiB | -1.27 GiB | 2026-12-15T23:07:12.904333+00:00 |
| Run charges | $24.0914 | +$2.0683 | 2026-12-15T23:07:12.909867+00:00 |
| Project charges | $82.6218 | +$2.0683 | 2026-12-15T23:07:12.909867+00:00 |
| Pending reservations | $0.7712 | -$0.9256 | 2026-12-15T23:07:12.909867+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33916,
      "partial": 703,
      "pending": 128,
      "blocked": 466,
      "total": 35213,
      "non_data_references": 31392,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 211,
      "partial_with_blocked_tables": 215
    },
    "tables": null,
    "completed_percent": 96.32,
    "as_of": "2026-12-15T23:07:04.173745+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89844482938,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 87217,
    "failed_tables": 662,
    "held_tables": 41,
    "known_batch_tables": 96093,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8832989336,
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
  "worker_checkpoint_utc": "2026-12-15T23:07:02.493647+00:00",
  "spending": {
    "run_usd": 24.0913557,
    "project_usd": 82.6218337,
    "project_pending_reservations_usd": 0.7712049999999999
  }
}
```
