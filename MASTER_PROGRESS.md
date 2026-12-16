# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:09:58.738871+00:00

**File processing:** ~98.78% (34568/34996); measured 2026-12-16T04:08:25.231351+00:00.

**Workers:** 0 active / 1 requested. Engineering: 1 active, 0 returned; supervisor: working; 21 retained legacy reports awaiting review.

**Activity:** Confirm the controller's supported reload path and reissue the exact CMS pilot once the patched overlay is loaded.

**Issue:** None reported

**Budget:** $49.33 / $100 run; $107.86 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 2, 'open': 53}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:04:57.717980+00:00 (301.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,568 | +2 | 2026-12-16T04:08:25.231351+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T04:08:25.231351+00:00 |
| Partial source files | 100 | -1 | 2026-12-16T04:08:25.231351+00:00 |
| Blocked source files | 211 | -1 | 2026-12-16T04:08:25.231351+00:00 |
| File coverage | 98.78% | +0.0057 pp | 2026-12-16T04:08:25.231351+00:00 |
| Validated batch tables | 101,034 | +26 | 2026-12-16T04:08:23.417080+00:00 |
| Output records | 9,250,366,212 | +7,486,173 | 2026-12-16T04:08:23.417080+00:00 |
| Accounted Parquet bytes | 99.79 GiB | +0.54 GiB | 2026-12-16T04:08:23.417080+00:00 |
| Failed batch tables | 499 | -1 | 2026-12-16T04:08:23.417080+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T04:08:23.417080+00:00 |
| Active conversion workers | 0 | -1 | 2026-12-16T04:09:58.738981+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T04:09:58.862743+00:00 |
| Returned repairs | 21 | +0 | 2026-12-16T04:09:58.862743+00:00 |
| Primary free space | 45.47 GiB | -0.51 GiB | 2026-12-16T04:09:58.738871+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T04:09:58.738871+00:00 |
| Run charges | $49.3339 | +$0.6045 | 2026-12-16T04:09:58.747706+00:00 |
| Project charges | $107.8643 | +$0.6045 | 2026-12-16T04:09:58.747706+00:00 |
| Pending reservations | $0.4136 | +$0.4136 | 2026-12-16T04:09:58.747706+00:00 |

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
    "as_of": "2026-12-16T04:08:25.231351+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107146190857,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92861,
    "failed_tables": 499,
    "held_tables": 41,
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
  "worker_checkpoint_utc": "2026-12-16T04:08:23.417080+00:00",
  "spending": {
    "run_usd": 49.3338578,
    "project_usd": 107.8643358,
    "project_pending_reservations_usd": 0.413565
  }
}
```
