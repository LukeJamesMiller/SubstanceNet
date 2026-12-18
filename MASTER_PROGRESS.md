# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-18T21:04:04.383037+00:00

**File processing:** ~99.88% (34943/34984); measured 2026-12-18T20:58:47.108489+00:00.

**Workers:** 8 active / 8 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-18T20:58:54.327957+00:00) · running · dispatcher selection 

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Converting and spot-checking for row-47-acs-2016-flat-sequence | 27/81 validated | 2 pilots, 2 spot checks, 0 mismatches this run

**Issue:** None reported

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 625, 'open': 27}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T20:58:58.489040+00:00 (305.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,943 | not refreshed | 2026-12-18T20:58:47.108489+00:00 |
| Pending source files | 26 | not refreshed | 2026-12-18T20:58:47.108489+00:00 |
| Partial source files | 3 | not refreshed | 2026-12-18T20:58:47.108489+00:00 |
| Blocked source files | 12 | not refreshed | 2026-12-18T20:58:47.108489+00:00 |
| File coverage | 99.88% | not refreshed | 2026-12-18T20:58:47.108489+00:00 |
| Validated batch tables | 102,179 | +27 | 2026-12-18T21:04:03.567169+00:00 |
| Output records | 9,497,889,096 | +7,687,224 | 2026-12-18T21:04:03.567169+00:00 |
| Accounted Parquet bytes | 130.31 GiB | +1.64 GiB | 2026-12-18T21:04:03.567169+00:00 |
| Failed batch tables | 248 | +0 | 2026-12-18T21:04:03.567169+00:00 |
| Held batch tables | 20 | +0 | 2026-12-18T21:04:03.567169+00:00 |
| Active conversion workers | 8 | +6 | 2026-12-18T21:04:03.567169+00:00 |
| Active repair agents | 0 | +0 | 2026-12-18T21:04:04.797538+00:00 |
| Returned repairs | 0 | +0 | 2026-12-18T21:04:04.797538+00:00 |
| Primary free space | 11.54 GiB | -2.05 GiB | 2026-12-18T21:04:04.383037+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-18T21:04:04.383037+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-18T21:04:04.448776+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-18T21:04:04.448776+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-18T21:04:04.448776+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 12,
      "catalog_asset_ids": 66605,
      "completed": 34943,
      "missing_reader_or_table_mapping": 12,
      "non_data_references": 31621,
      "partial": 3,
      "partial_with_blocked_tables": 1,
      "pending": 26,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 9,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18655,
      "pending": 121,
      "with_output_evidence": 102009,
      "without_matching_asset": 0
    },
    "completed_percent": 99.88,
    "as_of": "2026-12-18T20:58:47.108489+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 139916911542,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 94006,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102455,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9497889096,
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
    "disk_free_bytes": 2239410176,
    "available_bytes": 3668647936
  },
  "worker_checkpoint_utc": "2026-12-18T21:04:03.567169+00:00",
  "spending": {
    "run_usd": 205.8233808,
    "project_usd": 264.3538588,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
