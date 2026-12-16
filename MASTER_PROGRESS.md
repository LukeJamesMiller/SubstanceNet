# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T03:59:57.297895+00:00

**File processing:** ~98.77% (34566/34996); measured 2026-12-16T03:54:57.996542+00:00.

**Workers:** 1 active / 1 requested. Engineering: 0 active, 0 returned; supervisor: waiting_for_work; 21 retained legacy reports awaiting review.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $48.73 / $100 run; $107.26 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'open': 54, 'resolved': 1}; queued conversions: 2.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T03:54:56.801894+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,566 | +0 | 2026-12-16T03:54:57.996542+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T03:54:57.996542+00:00 |
| Partial source files | 101 | +0 | 2026-12-16T03:54:57.996542+00:00 |
| Blocked source files | 212 | +0 | 2026-12-16T03:54:57.996542+00:00 |
| File coverage | 98.77% | +0.0000 pp | 2026-12-16T03:54:57.996542+00:00 |
| Validated batch tables | 100,974 | +153 | 2026-12-16T03:59:56.648340+00:00 |
| Output records | 9,229,530,711 | +63,030,640 | 2026-12-16T03:59:56.648340+00:00 |
| Accounted Parquet bytes | 98.57 GiB | +1.04 GiB | 2026-12-16T03:59:56.648340+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T03:59:56.648340+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T03:59:56.648340+00:00 |
| Active conversion workers | 1 | +0 | 2026-12-16T03:59:56.648340+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T03:59:57.402217+00:00 |
| Returned repairs | 21 | +0 | 2026-12-16T03:59:57.402217+00:00 |
| Primary free space | 46.71 GiB | -1.07 GiB | 2026-12-16T03:59:57.297895+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T03:59:57.297895+00:00 |
| Run charges | $48.7294 | +$0.0000 | 2026-12-16T03:59:57.306005+00:00 |
| Project charges | $107.2599 | +$0.0000 | 2026-12-16T03:59:57.306005+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T03:59:57.306005+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34566,
      "partial": 101,
      "pending": 117,
      "blocked": 212,
      "total": 34996,
      "non_data_references": 31609,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 30
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 100658,
      "non_data_references": 18523,
      "blocked": 353,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 1260,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 98.77,
    "as_of": "2026-12-16T03:54:57.996542+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 105837565500,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92801,
    "failed_tables": 500,
    "held_tables": 41,
    "known_batch_tables": 101516,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9229530711,
    "reused_parquet_tables": 8173,
    "running_tables": 1,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 1,
    "configured_workers": 8,
    "requested_workers": 1,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 2251194368,
    "available_bytes": 7119597568
  },
  "worker_checkpoint_utc": "2026-12-16T03:59:56.648340+00:00",
  "spending": {
    "run_usd": 48.7293736,
    "project_usd": 107.2598516,
    "project_pending_reservations_usd": 0
  }
}
```
