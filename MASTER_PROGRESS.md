# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:45:11.132749+00:00

**File processing:** ~98.99% (34643/34996); measured 2026-12-16T04:43:00.504218+00:00.

**Workers:** 8 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: waiting_for_work; 7 retained legacy reports awaiting review.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $56.46 / $100 run; $114.99 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 3, 'open': 54}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:40:10.651205+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T04:43:00.504218+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T04:43:00.504218+00:00 |
| Partial source files | 26 | +0 | 2026-12-16T04:43:00.504218+00:00 |
| Blocked source files | 210 | +0 | 2026-12-16T04:43:00.504218+00:00 |
| File coverage | 98.99% | +0.0000 pp | 2026-12-16T04:43:00.504218+00:00 |
| Validated batch tables | 101,042 | +0 | 2026-12-16T04:45:10.470597+00:00 |
| Output records | 9,250,369,330 | +0 | 2026-12-16T04:45:10.470597+00:00 |
| Accounted Parquet bytes | 99.79 GiB | +0.00 GiB | 2026-12-16T04:45:10.470597+00:00 |
| Failed batch tables | 499 | +0 | 2026-12-16T04:45:10.470597+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T04:45:10.470597+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T04:45:10.470597+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T04:45:11.284323+00:00 |
| Returned repairs | 8 | +1 | 2026-12-16T04:45:11.284323+00:00 |
| Primary free space | 30.51 GiB | -11.37 GiB | 2026-12-16T04:45:11.132749+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T04:45:11.132749+00:00 |
| Run charges | $56.4558 | +$0.6293 | 2026-12-16T04:45:11.144264+00:00 |
| Project charges | $114.9863 | +$0.6293 | 2026-12-16T04:45:11.144264+00:00 |
| Pending reservations | $0.0000 | -$0.4349 | 2026-12-16T04:45:11.144264+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34643,
      "partial": 26,
      "pending": 117,
      "blocked": 210,
      "total": 34996,
      "non_data_references": 31609,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 26
    },
    "tables": null,
    "completed_percent": 98.99,
    "as_of": "2026-12-16T04:43:00.504218+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107146222526,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92869,
    "failed_tables": 499,
    "held_tables": 33,
    "known_batch_tables": 101582,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9250369330,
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
    "disk_free_bytes": 2251681792,
    "available_bytes": 7022219264
  },
  "worker_checkpoint_utc": "2026-12-16T04:45:10.470597+00:00",
  "spending": {
    "run_usd": 56.4558487,
    "project_usd": 114.9863267,
    "project_pending_reservations_usd": 0
  }
}
```
