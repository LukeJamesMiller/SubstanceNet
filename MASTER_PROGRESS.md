# SubstanceNet master progress

## Parquet master

**State:** stopped | **Observed UTC:** 2026-12-16T05:28:35.691574+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:22:52.573566+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: stopped; 6 retained legacy reports awaiting review.

**Activity:** Review controller patch and verify the refreshed product checkpoint; preserve scope tracking on additional ACS retries.

**Issue:** None reported

**Budget:** $66.75 / $100 run; $125.28 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 19, 'open': 587}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:25:15.831284+00:00 (199.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Validated batch tables | 101,059 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Output records | 9,255,210,699 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Accounted Parquet bytes | 99.96 GiB | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Failed batch tables | 1,032 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T05:28:35.691687+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T05:28:35.823429+00:00 |
| Returned repairs | 7 | +1 | 2026-12-16T05:28:35.823429+00:00 |
| Primary free space | 9.14 GiB | -0.00 GiB | 2026-12-16T05:28:35.691574+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T05:28:35.691574+00:00 |
| Run charges | $66.7530 | +$0.7034 | 2026-12-16T05:28:35.701749+00:00 |
| Project charges | $125.2835 | +$0.7034 | 2026-12-16T05:28:35.701749+00:00 |
| Pending reservations | $0.0000 | -$1.0001 | 2026-12-16T05:28:35.701749+00:00 |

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
      "blocked": 198,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 28
    },
    "tables": null,
    "completed_percent": 99.03,
    "as_of": "2026-12-16T05:22:52.573566+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107330040157,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92886,
    "failed_tables": 1032,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9255210699,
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
  "worker_checkpoint_utc": "2026-12-16T05:22:50.776989+00:00",
  "spending": {
    "run_usd": 66.7530136,
    "project_usd": 125.2834916,
    "project_pending_reservations_usd": 0
  }
}
```
