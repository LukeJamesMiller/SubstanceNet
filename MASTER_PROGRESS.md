# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:55:12.354529+00:00

**File processing:** ~98.99% (34643/34996); measured 2026-12-16T04:52:35.909514+00:00.

**Workers:** 1 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working; 6 retained legacy reports awaiting review.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $58.03 / $100 run; $116.56 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 5, 'open': 600}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:50:11.488275+00:00 (300.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T04:52:35.909514+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T04:52:35.909514+00:00 |
| Partial source files | 28 | +1 | 2026-12-16T04:52:35.909514+00:00 |
| Blocked source files | 210 | -1 | 2026-12-16T04:52:35.909514+00:00 |
| File coverage | 98.99% | +0.0000 pp | 2026-12-16T04:52:35.909514+00:00 |
| Validated batch tables | 101,045 | +1 | 2026-12-16T04:55:11.829735+00:00 |
| Output records | 9,251,224,605 | +284,721 | 2026-12-16T04:55:11.829735+00:00 |
| Accounted Parquet bytes | 99.87 GiB | +0.02 GiB | 2026-12-16T04:55:11.829735+00:00 |
| Failed batch tables | 1,045 | -2 | 2026-12-16T04:55:11.829735+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T04:55:11.829735+00:00 |
| Active conversion workers | 1 | +1 | 2026-12-16T04:55:11.829735+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T04:55:12.516098+00:00 |
| Returned repairs | 6 | -2 | 2026-12-16T04:55:12.516098+00:00 |
| Primary free space | 14.00 GiB | -1.47 GiB | 2026-12-16T04:55:12.354529+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T04:55:12.354529+00:00 |
| Run charges | $58.0312 | +$0.9908 | 2026-12-16T04:55:12.364988+00:00 |
| Project charges | $116.5617 | +$0.9908 | 2026-12-16T04:55:12.364988+00:00 |
| Pending reservations | $0.9247 | +$0.9247 | 2026-12-16T04:55:12.364988+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34643,
      "partial": 28,
      "pending": 115,
      "blocked": 210,
      "total": 34996,
      "non_data_references": 31609,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 28
    },
    "tables": null,
    "completed_percent": 98.99,
    "as_of": "2026-12-16T04:52:35.909514+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107239368668,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92872,
    "failed_tables": 1045,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 1,
    "reader_work_remaining": null,
    "records_written": 9251224605,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 1,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 2251165696,
    "available_bytes": 7229022208
  },
  "worker_checkpoint_utc": "2026-12-16T04:55:11.829735+00:00",
  "spending": {
    "run_usd": 58.0311823,
    "project_usd": 116.5616603,
    "project_pending_reservations_usd": 0.924675
  }
}
```
