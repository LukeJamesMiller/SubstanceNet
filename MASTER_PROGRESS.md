# SubstanceNet master progress

## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-15T22:27:04.722358+00:00

**File processing:** ~79.14% (27893/35245); measured 2026-12-15T22:22:09.266791+00:00.

**Workers:** 8 active / 8 requested. Engineering: 0 active, 0 returned.

**Activity:** Converting eligible retained census tables across source families

**Issue:** The private master is readable in a production sample, but the full deliverable is not verified. The coordinated conversion operation is active and the assembler explicitly refuses to refresh the source map while conversion writes are active. AtlasPlus retry completion is not established. Retain the existing map and reconcile the pool's next terminal receipt before refreshing and verifying the companion.

**Budget:** $16.87 / $100 run; $75.40 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:22:04.610194+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 27,893 | +1,306 | 2026-12-15T22:22:09.266791+00:00 |
| Pending source files | 5,685 | -1,494 | 2026-12-15T22:22:09.266791+00:00 |
| Partial source files | 709 | +0 | 2026-12-15T22:22:09.266791+00:00 |
| Blocked source files | 958 | +188 | 2026-12-15T22:22:09.266791+00:00 |
| File coverage | 79.14% | +3.7055 pp | 2026-12-15T22:22:09.266791+00:00 |
| Validated batch tables | 91,760 | +2,753 | 2026-12-15T22:27:04.128354+00:00 |
| Output records | 7,791,651,864 | +719,016,907 | 2026-12-15T22:27:04.128354+00:00 |
| Accounted Parquet bytes | 77.61 GiB | +4.20 GiB | 2026-12-15T22:27:04.128354+00:00 |
| Failed batch tables | 1,461 | +24 | 2026-12-15T22:27:04.128354+00:00 |
| Held batch tables | 89 | -1 | 2026-12-15T22:27:04.128354+00:00 |
| Active conversion workers | 8 | +0 | 2026-12-15T22:27:04.128354+00:00 |
| Active repair agents | 0 | +0 | 2026-12-15T22:27:04.729161+00:00 |
| Returned repairs | 0 | +0 | 2026-12-15T22:27:04.729161+00:00 |
| Primary free space | 72.47 GiB | -0.41 GiB | 2026-12-15T22:27:04.722358+00:00 |
| Data-volume free space | 6.78 GiB | -0.43 GiB | 2026-12-15T22:27:04.722358+00:00 |
| Run charges | $16.8672 | +$0.0000 | 2026-12-15T22:27:04.728092+00:00 |
| Project charges | $75.3977 | +$0.0000 | 2026-12-15T22:27:04.728092+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-15T22:27:04.728092+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 27893,
      "partial": 709,
      "pending": 5685,
      "blocked": 958,
      "total": 35245,
      "non_data_references": 31360,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 243,
      "partial_with_blocked_tables": 221
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 88892,
      "non_data_references": 405,
      "blocked": 5035,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 26462,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 0,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 79.14,
    "as_of": "2026-12-15T22:22:09.266791+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 83332272887,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 86418,
    "failed_tables": 1461,
    "held_tables": 89,
    "known_batch_tables": 93310,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 7791651864,
    "reused_parquet_tables": 5342,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Planning eligible census tables; retained completed outputs are reused",
    "resource_deferred": 0,
    "disk_free_bytes": 7280254976,
    "available_bytes": 6064242688
  },
  "worker_checkpoint_utc": "2026-12-15T22:27:04.128354+00:00",
  "spending": {
    "run_usd": 16.8672398,
    "project_usd": 75.3977178,
    "project_pending_reservations_usd": 0
  }
}
```
