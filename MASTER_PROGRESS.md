# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:12:12.946432+00:00

**File processing:** ~96.5% (33981/35213); measured 2026-12-15T23:09:30.415933+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: working.

**Activity:** Integrate returned exact repairs, run scoped production conversions, and reverify.

**Issue:** None reported

**Budget:** $26.05 / $100 run; $84.58 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:07:12.904333+00:00 (300.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,981 | +65 | 2026-12-15T23:09:30.415933+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:09:30.415933+00:00 |
| Partial source files | 638 | -65 | 2026-12-15T23:09:30.415933+00:00 |
| Blocked source files | 466 | +0 | 2026-12-15T23:09:30.415933+00:00 |
| File coverage | 96.50% | +0.1846 pp | 2026-12-15T23:09:30.415933+00:00 |
| Validated batch tables | 95,518 | +128 | 2026-12-15T23:09:28.555495+00:00 |
| Output records | 8,832,991,896 | +2,560 | 2026-12-15T23:09:28.555495+00:00 |
| Accounted Parquet bytes | 83.67 GiB | +0.00 GiB | 2026-12-15T23:09:28.555495+00:00 |
| Failed batch tables | 534 | -128 | 2026-12-15T23:09:28.555495+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:09:28.555495+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:12:12.946542+00:00 |
| Active repair agents | 2 | +1 | 2026-12-15T23:12:12.960423+00:00 |
| Returned repairs | 1 | -1 | 2026-12-15T23:12:12.960423+00:00 |
| Primary free space | 66.34 GiB | -0.37 GiB | 2026-12-15T23:12:12.946432+00:00 |
| Data-volume free space | 8.21 GiB | -0.66 GiB | 2026-12-15T23:12:12.946432+00:00 |
| Run charges | $26.0468 | +$1.9554 | 2026-12-15T23:12:12.951917+00:00 |
| Project charges | $84.5772 | +$1.9554 | 2026-12-15T23:12:12.951917+00:00 |
| Pending reservations | $0.4499 | -$0.3213 | 2026-12-15T23:12:12.951917+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33981,
      "partial": 638,
      "pending": 128,
      "blocked": 466,
      "total": 35213,
      "non_data_references": 31392,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 211,
      "partial_with_blocked_tables": 150
    },
    "tables": null,
    "completed_percent": 96.5,
    "as_of": "2026-12-15T23:09:30.415933+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89845268581,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 87345,
    "failed_tables": 534,
    "held_tables": 41,
    "known_batch_tables": 96093,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8832991896,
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
  "worker_checkpoint_utc": "2026-12-15T23:09:28.555495+00:00",
  "spending": {
    "run_usd": 26.0467632,
    "project_usd": 84.5772412,
    "project_pending_reservations_usd": 0.449905
  }
}
```
