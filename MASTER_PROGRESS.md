# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:32:13.742088+00:00

**File processing:** ~97.1% (33993/35010); measured 2026-12-15T23:31:56.467747+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 2 returned; supervisor: working.

**Activity:** Review FBI and row 47 repairs on return; IRS XLS and CMS CSV investigations are assigned.

**Issue:** None reported

**Budget:** $35.81 / $100 run; $94.34 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:27:13.648053+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,993 | +0 | 2026-12-15T23:31:56.467747+00:00 |
| Pending source files | 127 | -1 | 2026-12-15T23:31:56.467747+00:00 |
| Partial source files | 632 | +1 | 2026-12-15T23:31:56.467747+00:00 |
| Blocked source files | 258 | -186 | 2026-12-15T23:31:56.467747+00:00 |
| File coverage | 97.10% | baseline | 2026-12-15T23:31:56.467747+00:00 |
| Validated batch tables | 98,834 | +2 | 2026-12-15T23:31:54.164474+00:00 |
| Output records | 8,833,260,255 | +265,045 | 2026-12-15T23:31:54.164474+00:00 |
| Accounted Parquet bytes | 83.71 GiB | +0.01 GiB | 2026-12-15T23:31:54.164474+00:00 |
| Failed batch tables | 534 | +0 | 2026-12-15T23:31:54.164474+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:31:54.164474+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:32:13.742190+00:00 |
| Active repair agents | 2 | -1 | 2026-12-15T23:32:13.761237+00:00 |
| Returned repairs | 2 | +1 | 2026-12-15T23:32:13.761237+00:00 |
| Primary free space | 65.70 GiB | -0.14 GiB | 2026-12-15T23:32:13.742088+00:00 |
| Data-volume free space | 5.79 GiB | -0.68 GiB | 2026-12-15T23:32:13.742088+00:00 |
| Run charges | $35.8143 | +$2.1442 | 2026-12-15T23:32:13.749037+00:00 |
| Project charges | $94.3448 | +$2.1442 | 2026-12-15T23:32:13.749037+00:00 |
| Pending reservations | $0.4912 | -$0.4385 | 2026-12-15T23:32:13.749037+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33993,
      "partial": 632,
      "pending": 127,
      "blocked": 258,
      "total": 35010,
      "non_data_references": 31595,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 143
    },
    "tables": null,
    "completed_percent": 97.1,
    "as_of": "2026-12-15T23:31:56.467747+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89880510263,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 90661,
    "failed_tables": 534,
    "held_tables": 41,
    "known_batch_tables": 99409,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8833260255,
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
  "worker_checkpoint_utc": "2026-12-15T23:31:54.164474+00:00",
  "spending": {
    "run_usd": 35.8143231,
    "project_usd": 94.3448011,
    "project_pending_reservations_usd": 0.49122
  }
}
```
