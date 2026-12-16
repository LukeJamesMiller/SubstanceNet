# SubstanceNet master progress

## Parquet master

**State:** stopped | **Observed UTC:** 2026-12-16T04:33:01.020687+00:00

**File processing:** ~98.79% (34573/34996); measured 2026-12-16T04:23:12.421834+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: stopped; 14 retained legacy reports awaiting review.

**Activity:** Review returned ACS patch against exact frozen archive edition and selector grain; admit a scoped pilot if proved.

**Issue:** None reported

**Budget:** $54.26 / $100 run; $112.79 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 3, 'open': 54}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:30:01.241159+00:00 (179.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,573 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Pending source files | 117 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Partial source files | 96 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Blocked source files | 210 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| File coverage | 98.79% | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Validated batch tables | 101,042 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Output records | 9,250,369,330 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Accounted Parquet bytes | 99.79 GiB | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Failed batch tables | 499 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T04:33:01.020831+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T04:33:01.194792+00:00 |
| Returned repairs | 15 | -1 | 2026-12-16T04:33:01.194792+00:00 |
| Primary free space | 42.30 GiB | -0.00 GiB | 2026-12-16T04:33:01.020687+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T04:33:01.020687+00:00 |
| Run charges | $54.2550 | +$0.5748 | 2026-12-16T04:33:01.030444+00:00 |
| Project charges | $112.7855 | +$0.5748 | 2026-12-16T04:33:01.030444+00:00 |
| Pending reservations | $0.0000 | -$0.3685 | 2026-12-16T04:33:01.030444+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34573,
      "partial": 96,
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
    "completed_percent": 98.79,
    "as_of": "2026-12-16T04:23:12.421834+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107146222526,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92869,
    "failed_tables": 499,
    "held_tables": 33,
    "known_batch_tables": 101574,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9250369330,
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
  "worker_checkpoint_utc": "2026-12-16T04:23:10.629594+00:00",
  "spending": {
    "run_usd": 54.2550386,
    "project_usd": 112.7855166,
    "project_pending_reservations_usd": 0
  }
}
```
