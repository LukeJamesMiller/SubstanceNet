# SubstanceNet master progress

## Parquet master

**State:** reloading | **Observed UTC:** 2026-12-16T21:33:34.262395+00:00

**File processing:** ~99.13% (34681/34984); measured 2026-12-16T21:29:47.768841+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: reloading (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T21:29:47.800089+00:00) · returned · dispatcher selection  · validated 0, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **13 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 1 integrated, 0 validated.

**Repair policy:** read directions revision 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b at 2026-12-16T21:16:55.443322+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Controller activation requested: Activate tested exact documentary gates for LEHD and CMS at settled boundary; preserve native outputs and failed history..

**Controller:** next-04.3-native-recovery; owner direction read: 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b.

**Activity:** Confirm original dispositions after reload; prioritize census admission gaps and audit file eligibility against retained worklist.

**Issue:** Controller activation requested: Activate tested exact documentary gates for LEHD and CMS at settled boundary; preserve native outputs and failed history.

**Budget:** $117.37 / $130 run; $175.90 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 565, 'open': 52}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:31:55.685509+00:00 (98.6s; previous GitHub report)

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
| Active conversion workers | 0 | +0 | 2026-12-16T21:33:34.262578+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T21:33:34.441122+00:00 |
| Returned repairs | 2 | -1 | 2026-12-16T21:33:34.441122+00:00 |
| Primary free space | 12.78 GiB | -0.00 GiB | 2026-12-16T21:33:34.262395+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T21:33:34.262395+00:00 |
| Run charges | $117.3650 | +$0.1910 | 2026-12-16T21:33:34.276788+00:00 |
| Project charges | $175.8955 | +$0.1910 | 2026-12-16T21:33:34.276788+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T21:33:34.276788+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34681,
      "partial": 27,
      "pending": 115,
      "blocked": 161,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 26
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101523,
      "non_data_references": 18623,
      "blocked": 220,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 428,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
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
    "run_usd": 117.3650103,
    "project_usd": 175.8954883,
    "project_pending_reservations_usd": 0.329125
  }
}
```
