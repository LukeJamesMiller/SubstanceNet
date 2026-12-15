# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:17:13.330095+00:00

**File processing:** ~96.58% (33993/35196); measured 2026-12-15T23:15:00.617274+00:00.

**Workers:** 8 active / 8 requested. Engineering: 2 active, 0 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $28.12 / $100 run; $86.65 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:12:12.946432+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,993 | +12 | 2026-12-15T23:15:00.617274+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:15:00.617274+00:00 |
| Partial source files | 627 | -11 | 2026-12-15T23:15:00.617274+00:00 |
| Blocked source files | 448 | -18 | 2026-12-15T23:15:00.617274+00:00 |
| File coverage | 96.58% | baseline | 2026-12-15T23:15:00.617274+00:00 |
| Validated batch tables | 96,488 | +970 | 2026-12-15T23:17:12.852115+00:00 |
| Output records | 8,832,992,866 | +970 | 2026-12-15T23:17:12.852115+00:00 |
| Accounted Parquet bytes | 83.68 GiB | +0.01 GiB | 2026-12-15T23:17:12.852115+00:00 |
| Failed batch tables | 534 | +0 | 2026-12-15T23:17:12.852115+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:17:12.852115+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-15T23:17:12.852115+00:00 |
| Active repair agents | 2 | +0 | 2026-12-15T23:17:13.348319+00:00 |
| Returned repairs | 0 | -1 | 2026-12-15T23:17:13.348319+00:00 |
| Primary free space | 66.31 GiB | -0.03 GiB | 2026-12-15T23:17:13.330095+00:00 |
| Data-volume free space | 7.43 GiB | -0.78 GiB | 2026-12-15T23:17:13.330095+00:00 |
| Run charges | $28.1156 | +$2.0689 | 2026-12-15T23:17:13.336598+00:00 |
| Project charges | $86.6461 | +$2.0689 | 2026-12-15T23:17:13.336598+00:00 |
| Pending reservations | $1.1301 | +$0.6802 | 2026-12-15T23:17:13.336598+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33993,
      "partial": 627,
      "pending": 128,
      "blocked": 448,
      "total": 35196,
      "non_data_references": 31409,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 211,
      "partial_with_blocked_tables": 139
    },
    "tables": null,
    "completed_percent": 96.58,
    "as_of": "2026-12-15T23:15:00.617274+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89853741540,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 88315,
    "failed_tables": 534,
    "held_tables": 41,
    "known_batch_tables": 97071,
    "output_written_tables": 0,
    "pending_batch_tables": 8,
    "reader_work_remaining": null,
    "records_written": 8832992866,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 7981731840,
    "available_bytes": 6631206912
  },
  "worker_checkpoint_utc": "2026-12-15T23:17:12.852115+00:00",
  "spending": {
    "run_usd": 28.1156424,
    "project_usd": 86.6461204,
    "project_pending_reservations_usd": 1.1300750000000002
  }
}
```
