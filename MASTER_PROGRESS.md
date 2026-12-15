# SubstanceNet master progress

## Parquet master

**State:** starting | **Observed UTC:** 2026-12-15T21:57:00.309744+00:00

**File processing:** ~69.56% (24516/35245); measured 2026-12-15T21:52:05.690818+00:00.

**Workers:** 0 active / 8 requested. Engineering: deterministic only.

**Activity:** 

**Issue:** None reported

**Budget:** $16.73 / $100 run; $75.26 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

First observation (delta baseline established)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 24,516 | baseline | 2026-12-15T21:52:05.690818+00:00 |
| Pending source files | 9,295 | baseline | 2026-12-15T21:52:05.690818+00:00 |
| Partial source files | 599 | baseline | 2026-12-15T21:52:05.690818+00:00 |
| Blocked source files | 835 | baseline | 2026-12-15T21:52:05.690818+00:00 |
| File coverage | 69.56% | baseline | 2026-12-15T21:52:05.690818+00:00 |
| Validated batch tables | 85,227 | baseline | 2026-12-15T21:52:02.251186+00:00 |
| Output records | 6,293,140,110 | baseline | 2026-12-15T21:52:02.251186+00:00 |
| Accounted Parquet bytes | 64.82 GiB | baseline | 2026-12-15T21:52:02.251186+00:00 |
| Failed batch tables | 705 | baseline | 2026-12-15T21:52:02.251186+00:00 |
| Held batch tables | 290 | baseline | 2026-12-15T21:52:02.251186+00:00 |
| Active conversion workers | 0 | baseline | 2026-12-15T21:57:00.309936+00:00 |
| Active repair agents | 0 | baseline | 2026-12-15T21:57:00.328416+00:00 |
| Returned repairs | 0 | baseline | 2026-12-15T21:57:00.328416+00:00 |
| Primary free space | 84.35 GiB | baseline | 2026-12-15T21:57:00.309744+00:00 |
| Data-volume free space | 7.83 GiB | baseline | 2026-12-15T21:57:00.309744+00:00 |
| Run charges | $16.7288 | baseline | 2026-12-15T21:57:00.327438+00:00 |
| Project charges | $75.2593 | baseline | 2026-12-15T21:57:00.327438+00:00 |
| Pending reservations | $0.0000 | baseline | 2026-12-15T21:57:00.327438+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 24516,
      "partial": 599,
      "pending": 9295,
      "blocked": 835,
      "total": 35245,
      "non_data_references": 31360,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 243,
      "partial_with_blocked_tables": 108
    },
    "tables": null,
    "completed_percent": 69.56,
    "as_of": "2026-12-15T21:52:05.690818+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 69603991862,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 84762,
    "failed_tables": 705,
    "held_tables": 290,
    "known_batch_tables": 86228,
    "output_written_tables": 0,
    "pending_batch_tables": 6,
    "reader_work_remaining": null,
    "records_written": 6293140110,
    "reused_parquet_tables": 465,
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
  "worker_checkpoint_utc": "2026-12-15T21:52:02.251186+00:00",
  "spending": {
    "run_usd": 16.7287887,
    "project_usd": 75.2592667,
    "project_pending_reservations_usd": 0
  }
}
```
