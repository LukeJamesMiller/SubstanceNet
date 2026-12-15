# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:37:14.277599+00:00

**File processing:** ~97.12% (34002/35010); measured 2026-12-15T23:37:02.125672+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: working.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $38.39 / $100 run; $96.92 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:32:13.742088+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,002 | +9 | 2026-12-15T23:37:02.125672+00:00 |
| Pending source files | 118 | -9 | 2026-12-15T23:37:02.125672+00:00 |
| Partial source files | 632 | +0 | 2026-12-15T23:37:02.125672+00:00 |
| Blocked source files | 258 | +0 | 2026-12-15T23:37:02.125672+00:00 |
| File coverage | 97.12% | +0.0257 pp | 2026-12-15T23:37:02.125672+00:00 |
| Validated batch tables | 98,924 | +90 | 2026-12-15T23:37:12.432534+00:00 |
| Output records | 8,853,388,525 | +20,128,270 | 2026-12-15T23:37:12.432534+00:00 |
| Accounted Parquet bytes | 84.06 GiB | +0.35 GiB | 2026-12-15T23:37:12.432534+00:00 |
| Failed batch tables | 534 | +0 | 2026-12-15T23:37:12.432534+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:37:12.432534+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:37:12.432534+00:00 |
| Active repair agents | 1 | -1 | 2026-12-15T23:37:14.309508+00:00 |
| Returned repairs | 2 | +0 | 2026-12-15T23:37:14.309508+00:00 |
| Primary free space | 65.22 GiB | -0.48 GiB | 2026-12-15T23:37:14.277599+00:00 |
| Data-volume free space | 5.27 GiB | -0.52 GiB | 2026-12-15T23:37:14.277599+00:00 |
| Run charges | $38.3851 | +$2.5708 | 2026-12-15T23:37:14.289657+00:00 |
| Project charges | $96.9156 | +$2.5708 | 2026-12-15T23:37:14.289657+00:00 |
| Pending reservations | $0.7864 | +$0.2951 | 2026-12-15T23:37:14.289657+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34002,
      "partial": 632,
      "pending": 118,
      "blocked": 258,
      "total": 35010,
      "non_data_references": 31595,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 143
    },
    "tables": null,
    "completed_percent": 97.12,
    "as_of": "2026-12-15T23:37:02.125672+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 90256851582,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 90751,
    "failed_tables": 534,
    "held_tables": 41,
    "known_batch_tables": 99499,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8853388525,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 5660827648,
    "available_bytes": 7267987456
  },
  "worker_checkpoint_utc": "2026-12-15T23:37:12.432534+00:00",
  "spending": {
    "run_usd": 38.3851342,
    "project_usd": 96.9156122,
    "project_pending_reservations_usd": 0.78636
  }
}
```
