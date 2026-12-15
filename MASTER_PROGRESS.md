# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T22:52:11.926531+00:00

**File processing:** ~94.85% (33429/35245); measured 2026-12-15T22:48:03.995936+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 2 returned; supervisor: working.

**Activity:** Wait for AtlasPlus operation to settle, refresh map and confirm CMS retry receives a distinct operation ID.

**Issue:** None reported

**Budget:** $18.50 / $100 run; $77.03 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:47:11.202070+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,429 | +0 | 2026-12-15T22:48:03.995936+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T22:48:03.995936+00:00 |
| Partial source files | 709 | +0 | 2026-12-15T22:48:03.995936+00:00 |
| Blocked source files | 979 | +0 | 2026-12-15T22:48:03.995936+00:00 |
| File coverage | 94.85% | +0.0000 pp | 2026-12-15T22:48:03.995936+00:00 |
| Validated batch tables | 94,543 | +0 | 2026-12-15T22:48:01.491216+00:00 |
| Output records | 8,806,662,195 | +0 | 2026-12-15T22:48:01.491216+00:00 |
| Accounted Parquet bytes | 83.29 GiB | +0.00 GiB | 2026-12-15T22:48:01.491216+00:00 |
| Failed batch tables | 1,461 | +0 | 2026-12-15T22:48:01.491216+00:00 |
| Held batch tables | 89 | +0 | 2026-12-15T22:48:01.491216+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T22:52:11.926691+00:00 |
| Active repair agents | 0 | -1 | 2026-12-15T22:52:11.938038+00:00 |
| Returned repairs | 2 | +1 | 2026-12-15T22:52:11.938038+00:00 |
| Primary free space | 66.76 GiB | -0.00 GiB | 2026-12-15T22:52:11.926531+00:00 |
| Data-volume free space | 11.96 GiB | -0.24 GiB | 2026-12-15T22:52:11.926531+00:00 |
| Run charges | $18.4973 | +$0.4662 | 2026-12-15T22:52:11.933849+00:00 |
| Project charges | $77.0277 | +$0.4662 | 2026-12-15T22:52:11.933849+00:00 |
| Pending reservations | $0.0000 | -$0.3285 | 2026-12-15T22:52:11.933849+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33429,
      "partial": 709,
      "pending": 128,
      "blocked": 979,
      "total": 35245,
      "non_data_references": 31360,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 243,
      "partial_with_blocked_tables": 221
    },
    "tables": null,
    "completed_percent": 94.85,
    "as_of": "2026-12-15T22:48:03.995936+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89434763206,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 86418,
    "failed_tables": 1461,
    "held_tables": 89,
    "known_batch_tables": 96093,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8806662195,
    "reused_parquet_tables": 8125,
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
  "worker_checkpoint_utc": "2026-12-15T22:48:01.491216+00:00",
  "spending": {
    "run_usd": 18.497260999999998,
    "project_usd": 77.027739,
    "project_pending_reservations_usd": 0
  }
}
```
