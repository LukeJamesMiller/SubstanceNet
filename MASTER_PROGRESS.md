# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T03:39:54.958336+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T03:34:55.893358+00:00.

**Workers:** 1 active / 1 requested. Engineering: 0 active, 0 returned; supervisor: waiting_for_work; 21 retained legacy reports awaiting review.

**Activity:** Converting eligible retained census tables across source families

**Issue:** Planning eligible census tables; retained completed outputs are reused

**Budget:** $48.73 / $100 run; $107.26 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'open': 54, 'resolved': 1}; queued conversions: 2.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T03:34:54.675196+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| Partial source files | 102 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| Blocked source files | 212 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| File coverage | 98.77% | +0.0000 pp | 2026-12-16T03:34:55.893358+00:00 |
| Validated batch tables | 100,608 | +104 | 2026-12-16T03:39:54.815494+00:00 |
| Output records | 9,099,113,830 | +24,384,522 | 2026-12-16T03:39:54.815494+00:00 |
| Accounted Parquet bytes | 95.08 GiB | +0.60 GiB | 2026-12-16T03:39:54.815494+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T03:39:54.815494+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T03:39:54.815494+00:00 |
| Active conversion workers | 1 | +0 | 2026-12-16T03:39:54.815494+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T03:39:55.123132+00:00 |
| Returned repairs | 21 | +0 | 2026-12-16T03:39:55.123132+00:00 |
| Primary free space | 50.28 GiB | -0.64 GiB | 2026-12-16T03:39:54.958336+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T03:39:54.958336+00:00 |
| Run charges | $48.7294 | +$0.0000 | 2026-12-16T03:39:54.970014+00:00 |
| Project charges | $107.2599 | +$0.0000 | 2026-12-16T03:39:54.970014+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T03:39:54.970014+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34565,
      "partial": 102,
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
      "with_output_evidence": 100341,
      "non_data_references": 18523,
      "blocked": 353,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 1577,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 98.77,
    "as_of": "2026-12-16T03:34:55.893358+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 102089985636,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92435,
    "failed_tables": 500,
    "held_tables": 41,
    "known_batch_tables": 101150,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9099113830,
    "reused_parquet_tables": 8173,
    "running_tables": 1,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 1,
    "configured_workers": 8,
    "requested_workers": 1,
    "throttling_reason": "Planning eligible census tables; retained completed outputs are reused",
    "resource_deferred": 0,
    "disk_free_bytes": 2252550144,
    "available_bytes": 7044595712
  },
  "worker_checkpoint_utc": "2026-12-16T03:39:54.815494+00:00",
  "spending": {
    "run_usd": 48.7293736,
    "project_usd": 107.2598516,
    "project_pending_reservations_usd": 0
  }
}
```
