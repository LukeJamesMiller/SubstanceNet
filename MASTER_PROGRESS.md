# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:50:11.488275+00:00

**File processing:** ~98.99% (34643/34996); measured 2026-12-16T04:49:36.312442+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: working; 7 retained legacy reports awaiting review.

**Activity:** Inspect queued retry receipts and read back real output plus nested source traces before broad recovery.

**Issue:** None reported

**Budget:** $57.04 / $100 run; $115.57 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 4, 'open': 601}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:45:11.132749+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T04:49:36.312442+00:00 |
| Pending source files | 115 | -2 | 2026-12-16T04:49:36.312442+00:00 |
| Partial source files | 27 | +1 | 2026-12-16T04:49:36.312442+00:00 |
| Blocked source files | 211 | +1 | 2026-12-16T04:49:36.312442+00:00 |
| File coverage | 98.99% | +0.0000 pp | 2026-12-16T04:49:36.312442+00:00 |
| Validated batch tables | 101,044 | +2 | 2026-12-16T04:49:34.184320+00:00 |
| Output records | 9,250,939,884 | +570,554 | 2026-12-16T04:49:34.184320+00:00 |
| Accounted Parquet bytes | 99.85 GiB | +0.07 GiB | 2026-12-16T04:49:34.184320+00:00 |
| Failed batch tables | 1,047 | +548 | 2026-12-16T04:49:34.184320+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T04:49:34.184320+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-16T04:50:11.488464+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T04:50:11.641670+00:00 |
| Returned repairs | 8 | +0 | 2026-12-16T04:50:11.641670+00:00 |
| Primary free space | 15.46 GiB | -15.04 GiB | 2026-12-16T04:50:11.488275+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T04:50:11.488275+00:00 |
| Run charges | $57.0404 | +$0.5845 | 2026-12-16T04:50:11.499785+00:00 |
| Project charges | $115.5708 | +$0.5845 | 2026-12-16T04:50:11.499785+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T04:50:11.499785+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34643,
      "partial": 27,
      "pending": 115,
      "blocked": 211,
      "total": 34996,
      "non_data_references": 31609,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 27
    },
    "tables": null,
    "completed_percent": 98.99,
    "as_of": "2026-12-16T04:49:36.312442+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107217544224,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92871,
    "failed_tables": 1047,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9250939884,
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
  "worker_checkpoint_utc": "2026-12-16T04:49:34.184320+00:00",
  "spending": {
    "run_usd": 57.0403617,
    "project_usd": 115.5708397,
    "project_pending_reservations_usd": 0
  }
}
```
