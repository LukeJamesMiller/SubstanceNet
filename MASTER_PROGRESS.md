# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-17T00:56:58.068799+00:00

**File processing:** ~99.68% (34873/34984); measured 2026-12-17T00:55:01.479318+00:00.

**Workers:** 3 active / 8 requested. Engineering: 1 active, 1 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T00:56:35.011638+00:00) · running · 3 selected IDs

**Repair mode:** Solve blockers; **10 pending fixes** (switch at 15, resume at 5). Active workers: 3 conversion, 1 repair.

**Fixes since previous report:** 3 integrated, 2 validated.

**Repair policy:** read directions revision 021ccf675985406e6a50a71b9bb6db45c2572902f5ea92582d09b3f00ab712d4 at 2026-12-17T00:48:48.540301+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 021ccf675985406e6a50a71b9bb6db45c2572902f5ea92582d09b3f00ab712d4.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $181.88 / $210 run; $240.41 / $270 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 593, 'open': 33}; queued conversions: 1.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T00:52:01.569756+00:00 (296.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,873 | +3 | 2026-12-17T00:55:01.479318+00:00 |
| Pending source files | 73 | +0 | 2026-12-17T00:55:01.479318+00:00 |
| Partial source files | 5 | +0 | 2026-12-17T00:55:01.479318+00:00 |
| Blocked source files | 33 | -3 | 2026-12-17T00:55:01.479318+00:00 |
| File coverage | 99.68% | +0.0086 pp | 2026-12-17T00:55:01.479318+00:00 |
| Validated batch tables | 101,890 | +5 | 2026-12-17T00:56:48.429117+00:00 |
| Output records | 9,438,568,284 | +19 | 2026-12-17T00:56:48.429117+00:00 |
| Accounted Parquet bytes | 120.53 GiB | +0.00 GiB | 2026-12-17T00:56:48.429117+00:00 |
| Failed batch tables | 273 | -8 | 2026-12-17T00:56:48.429117+00:00 |
| Held batch tables | 21 | +0 | 2026-12-17T00:56:48.429117+00:00 |
| Active conversion workers | 3 | +3 | 2026-12-17T00:56:48.429117+00:00 |
| Active repair agents | 1 | +1 | 2026-12-17T00:56:58.297754+00:00 |
| Returned repairs | 1 | +1 | 2026-12-17T00:56:58.297754+00:00 |
| Primary free space | 2.78 GiB | -0.01 GiB | 2026-12-17T00:56:58.068799+00:00 |
| Data-volume free space | 4.97 GiB | -0.00 GiB | 2026-12-17T00:56:58.068799+00:00 |
| Run charges | $181.8825 | +$2.5655 | 2026-12-17T00:56:58.087709+00:00 |
| Project charges | $240.4130 | +$2.5655 | 2026-12-17T00:56:58.087709+00:00 |
| Pending reservations | $0.8103 | +$0.4812 | 2026-12-17T00:56:58.087709+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34873,
      "partial": 5,
      "pending": 73,
      "blocked": 33,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 4
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101747,
      "non_data_references": 18655,
      "blocked": 38,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 354,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.68,
    "as_of": "2026-12-17T00:55:01.479318+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129422170108,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93717,
    "failed_tables": 273,
    "held_tables": 21,
    "known_batch_tables": 102187,
    "output_written_tables": 0,
    "pending_batch_tables": 3,
    "reader_work_remaining": null,
    "records_written": 9438568284,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 3,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 5339815936,
    "available_bytes": 7109881856
  },
  "worker_checkpoint_utc": "2026-12-17T00:56:48.429117+00:00",
  "spending": {
    "run_usd": 181.8824901,
    "project_usd": 240.4129681,
    "project_pending_reservations_usd": 0.8103199999999999
  }
}
```
