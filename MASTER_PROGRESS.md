# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T21:38:38.131669+00:00

**File processing:** ~99.13% (34681/34984); measured 2026-12-16T21:29:47.768841+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 1 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Repair mode:** Solve blockers; **11 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b at 2026-12-16T21:16:55.443322+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b.

**Activity:** Confirm original dispositions after reload; prioritize census admission gaps and audit file eligibility against retained worklist.

**Issue:** None reported

**Budget:** $119.25 / $130 run; $177.78 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 568, 'open': 52}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:33:41.423765+00:00 (296.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,681 | not refreshed | 2026-12-16T21:29:47.768841+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T21:29:47.768841+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T21:29:47.768841+00:00 |
| Blocked source files | 161 | not refreshed | 2026-12-16T21:29:47.768841+00:00 |
| File coverage | 99.13% | not refreshed | 2026-12-16T21:29:47.768841+00:00 |
| Validated batch tables | 101,666 | not refreshed | 2026-12-16T21:29:45.584352+00:00 |
| Output records | 9,407,335,998 | not refreshed | 2026-12-16T21:29:45.584352+00:00 |
| Accounted Parquet bytes | 120.03 GiB | not refreshed | 2026-12-16T21:29:45.584352+00:00 |
| Failed batch tables | 425 | not refreshed | 2026-12-16T21:29:45.584352+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T21:29:45.584352+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T21:38:38.131868+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T21:38:38.305220+00:00 |
| Returned repairs | 1 | -1 | 2026-12-16T21:38:38.305220+00:00 |
| Primary free space | 12.78 GiB | -0.01 GiB | 2026-12-16T21:38:38.131669+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T21:38:38.131669+00:00 |
| Run charges | $119.2505 | +$1.8855 | 2026-12-16T21:38:38.146384+00:00 |
| Project charges | $177.7810 | +$1.8855 | 2026-12-16T21:38:38.146384+00:00 |
| Pending reservations | $1.7997 | +$1.4706 | 2026-12-16T21:38:38.146384+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 161,
      "catalog_asset_ids": 66605,
      "completed": 34681,
      "missing_reader_or_table_mapping": 25,
      "non_data_references": 31621,
      "partial": 27,
      "partial_with_blocked_tables": 26,
      "pending": 115,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 220,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18623,
      "pending": 428,
      "with_output_evidence": 101523,
      "without_matching_asset": 0
    },
    "completed_percent": 99.13,
    "as_of": "2026-12-16T21:29:47.768841+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 128882530313,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93493,
    "failed_tables": 425,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9407335998,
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
  "worker_checkpoint_utc": "2026-12-16T21:29:45.584352+00:00",
  "spending": {
    "run_usd": 119.2505441,
    "project_usd": 177.7810221,
    "project_pending_reservations_usd": 1.79971
  }
}
```
