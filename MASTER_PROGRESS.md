# SubstanceNet master progress

## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-15T22:02:01.212944+00:00

**File processing:** ~69.56% (24516/35245); measured 2026-12-15T21:52:05.690818+00:00.

**Workers:** 8 active / 8 requested. Engineering: 0 active, 0 returned.

**Activity:** Converting eligible retained census tables across source families

**Issue:** The private master is readable in a production sample, but the full deliverable is not verified. The coordinated conversion operation is active and the assembler explicitly refuses to refresh the source map while conversion writes are active. AtlasPlus retry completion is not established. Retain the existing map and reconcile the pool's next terminal receipt before refreshing and verifying the companion.

**Budget:** $16.87 / $100 run; $75.40 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T21:57:00.309744+00:00 (300.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 24,516 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Pending source files | 9,295 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Partial source files | 599 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Blocked source files | 835 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| File coverage | 69.56% | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Validated batch tables | 85,367 | +140 | 2026-12-15T22:02:01.027270+00:00 |
| Output records | 6,346,697,636 | +53,557,526 | 2026-12-15T22:02:01.027270+00:00 |
| Accounted Parquet bytes | 65.27 GiB | +0.45 GiB | 2026-12-15T22:02:01.027270+00:00 |
| Failed batch tables | 724 | +19 | 2026-12-15T22:02:01.027270+00:00 |
| Held batch tables | 260 | -30 | 2026-12-15T22:02:01.027270+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-15T22:02:01.027270+00:00 |
| Active repair agents | 0 | +0 | 2026-12-15T22:02:01.229719+00:00 |
| Returned repairs | 0 | +0 | 2026-12-15T22:02:01.229719+00:00 |
| Primary free space | 79.23 GiB | -5.13 GiB | 2026-12-15T22:02:01.212944+00:00 |
| Data-volume free space | 12.05 GiB | +4.22 GiB | 2026-12-15T22:02:01.212944+00:00 |
| Run charges | $16.8672 | +$0.1385 | 2026-12-15T22:02:01.228488+00:00 |
| Project charges | $75.3977 | +$0.1385 | 2026-12-15T22:02:01.228488+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-15T22:02:01.228488+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 835,
      "catalog_asset_ids": 66605,
      "completed": 24516,
      "missing_reader_or_table_mapping": 243,
      "non_data_references": 31360,
      "partial": 599,
      "partial_with_blocked_tables": 108,
      "pending": 9295,
      "total": 35245,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 4503,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 0,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 9,
      "non_data_references": 405,
      "pending": 30774,
      "with_output_evidence": 85112,
      "without_matching_asset": 0
    },
    "completed_percent": 69.56,
    "as_of": "2026-12-15T21:52:05.690818+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 70083192044,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 84844,
    "failed_tables": 724,
    "held_tables": 260,
    "known_batch_tables": 86359,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 6346697636,
    "reused_parquet_tables": 523,
    "running_tables": 8,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Planning eligible census tables; retained completed outputs are reused",
    "resource_deferred": 0,
    "disk_free_bytes": 12942700544,
    "available_bytes": 6391451648
  },
  "worker_checkpoint_utc": "2026-12-15T22:02:01.027270+00:00",
  "spending": {
    "run_usd": 16.8672398,
    "project_usd": 75.3977178,
    "project_pending_reservations_usd": 0
  }
}
```
