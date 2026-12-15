# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:42:15.013644+00:00

**File processing:** ~98.31% (34418/35010); measured 2026-12-15T23:38:36.536849+00:00.

**Workers:** 8 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $39.26 / $100 run; $97.79 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:37:14.277599+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,418 | +416 | 2026-12-15T23:38:36.536849+00:00 |
| Pending source files | 118 | +0 | 2026-12-15T23:38:36.536849+00:00 |
| Partial source files | 218 | -414 | 2026-12-15T23:38:36.536849+00:00 |
| Blocked source files | 256 | -2 | 2026-12-15T23:38:36.536849+00:00 |
| File coverage | 98.31% | +1.1882 pp | 2026-12-15T23:38:36.536849+00:00 |
| Validated batch tables | 98,943 | +19 | 2026-12-15T23:42:14.216768+00:00 |
| Output records | 8,856,468,624 | +3,080,099 | 2026-12-15T23:42:14.216768+00:00 |
| Accounted Parquet bytes | 84.30 GiB | +0.24 GiB | 2026-12-15T23:42:14.216768+00:00 |
| Failed batch tables | 507 | -27 | 2026-12-15T23:42:14.216768+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:42:14.216768+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-15T23:42:14.216768+00:00 |
| Active repair agents | 2 | +1 | 2026-12-15T23:42:15.135188+00:00 |
| Returned repairs | 1 | -1 | 2026-12-15T23:42:15.135188+00:00 |
| Primary free space | 64.27 GiB | -0.95 GiB | 2026-12-15T23:42:15.013644+00:00 |
| Data-volume free space | 4.06 GiB | -1.22 GiB | 2026-12-15T23:42:15.013644+00:00 |
| Run charges | $39.2584 | +$0.8733 | 2026-12-15T23:42:15.063086+00:00 |
| Project charges | $97.7889 | +$0.8733 | 2026-12-15T23:42:15.063086+00:00 |
| Pending reservations | $0.3387 | -$0.4477 | 2026-12-15T23:42:15.063086+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34418,
      "partial": 218,
      "pending": 118,
      "blocked": 256,
      "total": 35010,
      "non_data_references": 31595,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 143
    },
    "tables": null,
    "completed_percent": 98.31,
    "as_of": "2026-12-15T23:38:36.536849+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 90519567341,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 90770,
    "failed_tables": 507,
    "held_tables": 41,
    "known_batch_tables": 99499,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8856468624,
    "reused_parquet_tables": 8173,
    "running_tables": 8,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 4359041024,
    "available_bytes": 5976363008
  },
  "worker_checkpoint_utc": "2026-12-15T23:42:14.216768+00:00",
  "spending": {
    "run_usd": 39.2584311,
    "project_usd": 97.7889091,
    "project_pending_reservations_usd": 0.338665
  }
}
```
