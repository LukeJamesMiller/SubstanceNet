# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:14:59.210170+00:00

**File processing:** ~98.78% (34568/34996); measured 2026-12-16T04:14:28.618959+00:00.

**Workers:** 0 active / 1 requested. Engineering: 0 active, 1 returned; supervisor: working; 19 retained legacy reports awaiting review.

**Activity:** Inspect five-ID canonical receipt, then schedule confirmed siblings with the same scoped reader if validated.

**Issue:** None reported

**Budget:** $50.38 / $100 run; $108.91 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 2, 'open': 53}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:09:58.738871+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,568 | +0 | 2026-12-16T04:14:28.618959+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T04:14:28.618959+00:00 |
| Partial source files | 100 | +0 | 2026-12-16T04:14:28.618959+00:00 |
| Blocked source files | 211 | +0 | 2026-12-16T04:14:28.618959+00:00 |
| File coverage | 98.78% | +0.0000 pp | 2026-12-16T04:14:28.618959+00:00 |
| Validated batch tables | 101,034 | +0 | 2026-12-16T04:14:26.826335+00:00 |
| Output records | 9,250,366,212 | +0 | 2026-12-16T04:14:26.826335+00:00 |
| Accounted Parquet bytes | 99.79 GiB | +0.00 GiB | 2026-12-16T04:14:26.826335+00:00 |
| Failed batch tables | 504 | +5 | 2026-12-16T04:14:26.826335+00:00 |
| Held batch tables | 36 | -5 | 2026-12-16T04:14:26.826335+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T04:14:59.210305+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T04:14:59.366362+00:00 |
| Returned repairs | 20 | -1 | 2026-12-16T04:14:59.366362+00:00 |
| Primary free space | 44.68 GiB | -0.79 GiB | 2026-12-16T04:14:59.210170+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T04:14:59.210170+00:00 |
| Run charges | $50.3825 | +$1.0487 | 2026-12-16T04:14:59.218758+00:00 |
| Project charges | $108.9130 | +$1.0487 | 2026-12-16T04:14:59.218758+00:00 |
| Pending reservations | $0.4106 | -$0.0029 | 2026-12-16T04:14:59.218758+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34568,
      "partial": 100,
      "pending": 117,
      "blocked": 211,
      "total": 34996,
      "non_data_references": 31609,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 30
    },
    "tables": null,
    "completed_percent": 98.78,
    "as_of": "2026-12-16T04:14:28.618959+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107146190857,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92861,
    "failed_tables": 504,
    "held_tables": 36,
    "known_batch_tables": 101574,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9250366212,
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
  "worker_checkpoint_utc": "2026-12-16T04:14:26.826335+00:00",
  "spending": {
    "run_usd": 50.3825352,
    "project_usd": 108.9130132,
    "project_pending_reservations_usd": 0.410625
  }
}
```
