# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-17T00:07:53.793630+00:00

**File processing:** ~99.51% (34814/34984); measured 2026-12-17T00:03:52.919699+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T00:03:52.972288+00:00) · returned · 2 selected IDs · validated 2, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **9 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 1 integrated, 1 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Integrate the workbook and JSON repairs as they return; admit the large ACS archive only after measured safe placement.

**Issue:** None reported

**Budget:** $171.40 / $180 run; $229.93 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 584, 'open': 41}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T00:02:53.436653+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,814 | +7 | 2026-12-17T00:03:52.919699+00:00 |
| Pending source files | 73 | +0 | 2026-12-17T00:03:52.919699+00:00 |
| Partial source files | 16 | +2 | 2026-12-17T00:03:52.919699+00:00 |
| Blocked source files | 81 | -9 | 2026-12-17T00:03:52.919699+00:00 |
| File coverage | 99.51% | +0.0200 pp | 2026-12-17T00:03:52.919699+00:00 |
| Validated batch tables | 101,824 | +9 | 2026-12-17T00:03:46.491471+00:00 |
| Output records | 9,438,567,587 | +9 | 2026-12-17T00:03:46.491471+00:00 |
| Accounted Parquet bytes | 120.50 GiB | +0.00 GiB | 2026-12-17T00:03:46.491471+00:00 |
| Failed batch tables | 342 | -9 | 2026-12-17T00:03:46.491471+00:00 |
| Held batch tables | 21 | +0 | 2026-12-17T00:03:46.491471+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-17T00:07:53.793910+00:00 |
| Active repair agents | 1 | -1 | 2026-12-17T00:07:53.993993+00:00 |
| Returned repairs | 2 | +1 | 2026-12-17T00:07:53.993993+00:00 |
| Primary free space | 5.40 GiB | -0.08 GiB | 2026-12-17T00:07:53.793630+00:00 |
| Data-volume free space | 5.21 GiB | -0.00 GiB | 2026-12-17T00:07:53.793630+00:00 |
| Run charges | $171.4028 | +$2.7124 | 2026-12-17T00:07:53.811945+00:00 |
| Project charges | $229.9333 | +$2.7124 | 2026-12-17T00:07:53.811945+00:00 |
| Pending reservations | $1.6482 | -$1.2870 | 2026-12-17T00:07:53.811945+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34814,
      "partial": 16,
      "pending": 73,
      "blocked": 81,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 15
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101681,
      "non_data_references": 18655,
      "blocked": 104,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 354,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.51,
    "as_of": "2026-12-17T00:03:52.919699+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129384781934,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93651,
    "failed_tables": 342,
    "held_tables": 21,
    "known_batch_tables": 102187,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9438567587,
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
  "worker_checkpoint_utc": "2026-12-17T00:03:46.491471+00:00",
  "spending": {
    "run_usd": 171.4028418,
    "project_usd": 229.9333198,
    "project_pending_reservations_usd": 1.6482
  }
}
```
