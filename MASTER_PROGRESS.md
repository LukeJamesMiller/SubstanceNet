# SubstanceNet master progress

## Parquet master

**State:** starting | **Observed UTC:** 2026-12-16T21:33:41.423765+00:00

**File processing:** ~99.13% (34681/34984); measured 2026-12-16T21:29:47.768841+00:00.

**Workers:** 0 active / 8 requested. Engineering: deterministic only; 2 retained legacy reports awaiting review.

**Repair mode:** Solve blockers; **10 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 3 validated.

**Repair policy:** read directions revision 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b at 2026-12-16T21:16:55.443322+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b.

**Activity:** starting

**Issue:** None reported

**Budget:** $117.37 / $130 run; $175.90 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 568, 'open': 49}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:33:34.262395+00:00 (7.2s; previous GitHub report)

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
| Active conversion workers | 0 | +0 | 2026-12-16T21:33:41.423925+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T21:33:41.584221+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T21:33:41.584221+00:00 |
| Primary free space | 12.78 GiB | -0.00 GiB | 2026-12-16T21:33:41.423765+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T21:33:41.423765+00:00 |
| Run charges | $117.3650 | +$0.0000 | 2026-12-16T21:33:41.438381+00:00 |
| Project charges | $175.8955 | +$0.0000 | 2026-12-16T21:33:41.438381+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T21:33:41.438381+00:00 |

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
    "tables": null,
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
