# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:02:12.739092+00:00

**File processing:** ~96.3% (33910/35213); measured 2026-12-15T23:01:35.199186+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 2 returned; supervisor: working.

**Activity:** Check HUD pilot terminal receipt and submit remaining exact IDs; prepare guarded LEHD journal relink after coordinator is idle. FCC and LEHD source-map engineering delegated.

**Issue:** None reported

**Budget:** $22.02 / $100 run; $80.55 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:57:12.702492+00:00 (300.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,910 | +0 | 2026-12-15T23:01:35.199186+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:01:35.199186+00:00 |
| Partial source files | 709 | +0 | 2026-12-15T23:01:35.199186+00:00 |
| Blocked source files | 466 | -32 | 2026-12-15T23:01:35.199186+00:00 |
| File coverage | 96.30% | baseline | 2026-12-15T23:01:35.199186+00:00 |
| Validated batch tables | 95,123 | +3 | 2026-12-15T23:01:31.992627+00:00 |
| Output records | 8,806,719,160 | +9,660 | 2026-12-15T23:01:31.992627+00:00 |
| Accounted Parquet bytes | 83.30 GiB | +0.00 GiB | 2026-12-15T23:01:31.992627+00:00 |
| Failed batch tables | 881 | -3 | 2026-12-15T23:01:31.992627+00:00 |
| Held batch tables | 89 | +0 | 2026-12-15T23:01:31.992627+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:02:12.739229+00:00 |
| Active repair agents | 3 | +0 | 2026-12-15T23:02:12.751502+00:00 |
| Returned repairs | 2 | +2 | 2026-12-15T23:02:12.751502+00:00 |
| Primary free space | 66.72 GiB | -0.03 GiB | 2026-12-15T23:02:12.739092+00:00 |
| Data-volume free space | 10.14 GiB | -0.66 GiB | 2026-12-15T23:02:12.739092+00:00 |
| Run charges | $22.0230 | +$2.3077 | 2026-12-15T23:02:12.744765+00:00 |
| Project charges | $80.5535 | +$2.3077 | 2026-12-15T23:02:12.744765+00:00 |
| Pending reservations | $1.6968 | -$0.4199 | 2026-12-15T23:02:12.744765+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33910,
      "partial": 709,
      "pending": 128,
      "blocked": 466,
      "total": 35213,
      "non_data_references": 31392,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 211,
      "partial_with_blocked_tables": 221
    },
    "tables": null,
    "completed_percent": 96.3,
    "as_of": "2026-12-15T23:01:35.199186+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89444385737,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 86998,
    "failed_tables": 881,
    "held_tables": 89,
    "known_batch_tables": 96093,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8806719160,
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
  "worker_checkpoint_utc": "2026-12-15T23:01:31.992627+00:00",
  "spending": {
    "run_usd": 22.023009599999998,
    "project_usd": 80.5534876,
    "project_pending_reservations_usd": 1.696785
  }
}
```
