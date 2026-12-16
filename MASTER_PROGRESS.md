# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T05:00:12.636685+00:00

**File processing:** ~98.99% (34643/34996); measured 2026-12-16T04:56:31.163736+00:00.

**Workers:** 1 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: waiting_for_work; 6 retained legacy reports awaiting review.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $59.60 / $100 run; $118.13 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 7, 'open': 599}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:55:12.354529+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| Blocked source files | 210 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| File coverage | 98.99% | +0.0000 pp | 2026-12-16T04:56:31.163736+00:00 |
| Validated batch tables | 101,047 | +2 | 2026-12-16T05:00:11.841353+00:00 |
| Output records | 9,251,794,047 | +569,442 | 2026-12-16T05:00:11.841353+00:00 |
| Accounted Parquet bytes | 99.91 GiB | +0.03 GiB | 2026-12-16T05:00:11.841353+00:00 |
| Failed batch tables | 1,043 | -2 | 2026-12-16T05:00:11.841353+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T05:00:11.841353+00:00 |
| Active conversion workers | 1 | +0 | 2026-12-16T05:00:11.841353+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T05:00:12.804225+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T05:00:12.804225+00:00 |
| Primary free space | 13.17 GiB | -0.83 GiB | 2026-12-16T05:00:12.636685+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T05:00:12.636685+00:00 |
| Run charges | $59.6009 | +$1.5697 | 2026-12-16T05:00:12.649076+00:00 |
| Project charges | $118.1313 | +$1.5697 | 2026-12-16T05:00:12.649076+00:00 |
| Pending reservations | $0.5209 | -$0.4038 | 2026-12-16T05:00:12.649076+00:00 |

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
    "as_of": "2026-12-16T04:56:31.163736+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107272519468,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92874,
    "failed_tables": 1043,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9251794047,
    "reused_parquet_tables": 8173,
    "running_tables": 1,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 1,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 2251042816,
    "available_bytes": 7163527168
  },
  "worker_checkpoint_utc": "2026-12-16T05:00:11.841353+00:00",
  "spending": {
    "run_usd": 59.6008653,
    "project_usd": 118.1313433,
    "project_pending_reservations_usd": 0.52087
  }
}
```
