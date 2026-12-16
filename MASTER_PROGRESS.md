# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T23:57:53.135809+00:00

**File processing:** ~99.45% (34792/34984); measured 2026-12-16T23:54:21.856463+00:00.

**Workers:** 7 active / 8 requested. Engineering: 1 active, 1 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T23:57:32.476778+00:00) · running · 7 selected IDs

**Repair mode:** Solve blockers; **9 pending fixes** (switch at 15, resume at 5). Active workers: 7 conversion, 1 repair.

**Fixes since previous report:** 2 integrated, 1 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $166.06 / $180 run; $224.59 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 581, 'open': 44}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-16T23:52:52.944100+00:00 (300.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,792 | +24 | 2026-12-16T23:54:21.856463+00:00 |
| Pending source files | 73 | -10 | 2026-12-16T23:54:21.856463+00:00 |
| Partial source files | 14 | +0 | 2026-12-16T23:54:21.856463+00:00 |
| Blocked source files | 105 | -14 | 2026-12-16T23:54:21.856463+00:00 |
| File coverage | 99.45% | +0.0686 pp | 2026-12-16T23:54:21.856463+00:00 |
| Validated batch tables | 101,801 | +25 | 2026-12-16T23:57:49.510434+00:00 |
| Output records | 9,435,979,768 | +33,110 | 2026-12-16T23:57:49.510434+00:00 |
| Accounted Parquet bytes | 120.45 GiB | +0.00 GiB | 2026-12-16T23:57:49.510434+00:00 |
| Failed batch tables | 359 | -21 | 2026-12-16T23:57:49.510434+00:00 |
| Held batch tables | 21 | +0 | 2026-12-16T23:57:49.510434+00:00 |
| Active conversion workers | 7 | +7 | 2026-12-16T23:57:49.510434+00:00 |
| Active repair agents | 1 | -1 | 2026-12-16T23:57:53.334032+00:00 |
| Returned repairs | 1 | +0 | 2026-12-16T23:57:53.334032+00:00 |
| Primary free space | 6.34 GiB | -0.43 GiB | 2026-12-16T23:57:53.135809+00:00 |
| Data-volume free space | 5.57 GiB | -0.00 GiB | 2026-12-16T23:57:53.135809+00:00 |
| Run charges | $166.0565 | +$2.8924 | 2026-12-16T23:57:53.154213+00:00 |
| Project charges | $224.5869 | +$2.8924 | 2026-12-16T23:57:53.154213+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T23:57:53.154213+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34792,
      "partial": 14,
      "pending": 73,
      "blocked": 105,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 13
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101657,
      "non_data_references": 18655,
      "blocked": 128,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 354,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.45,
    "as_of": "2026-12-16T23:54:21.856463+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129331278055,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93628,
    "failed_tables": 359,
    "held_tables": 21,
    "known_batch_tables": 102187,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9435979768,
    "reused_parquet_tables": 8173,
    "running_tables": 6,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 7,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 5983326208,
    "available_bytes": 6269935616
  },
  "worker_checkpoint_utc": "2026-12-16T23:57:49.510434+00:00",
  "spending": {
    "run_usd": 166.05647,
    "project_usd": 224.586948,
    "project_pending_reservations_usd": 0.329125
  }
}
```
