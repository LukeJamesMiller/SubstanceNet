# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T18:40:44.825948+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T18:39:28.995877+00:00.

**Workers:** 2 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T18:39:50.568034+00:00) · running · 49 selected IDs

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 2 conversion, 3 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176 at 2026-12-16T18:38:13.884070+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Resource admission: memory headroom 5838520320 bytes, next minimum 402653184; output headroom 16101376 bytes, next minimum 402653184; cache headroom 1366228992 bytes, next minimum 0; journal filesystem headroom 1366228992 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176.

**Activity:** Converting eligible retained census tables across source families

**Issue:** Resource admission: memory headroom 5838520320 bytes, next minimum 402653184; output headroom 16101376 bytes, next minimum 402653184; cache headroom 1366228992 bytes, next minimum 0; journal filesystem headroom 1366228992 bytes

**Budget:** $101.34 / $130 run; $159.87 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 512, 'open': 104}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T18:10:56.104502+00:00 (1788.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| Blocked source files | 197 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T18:39:28.995877+00:00 |
| Validated batch tables | 101,598 | +4 | 2026-12-16T18:40:44.727719+00:00 |
| Output records | 9,392,467,883 | +1,141,108 | 2026-12-16T18:40:44.727719+00:00 |
| Accounted Parquet bytes | 117.83 GiB | +0.02 GiB | 2026-12-16T18:40:44.727719+00:00 |
| Failed batch tables | 484 | -6 | 2026-12-16T18:40:44.727719+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T18:40:44.727719+00:00 |
| Active conversion workers | 2 | +2 | 2026-12-16T18:40:44.727719+00:00 |
| Active repair agents | 3 | +3 | 2026-12-16T18:40:44.982753+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T18:40:44.982753+00:00 |
| Primary free space | 1.26 GiB | +0.47 GiB | 2026-12-16T18:40:44.825948+00:00 |
| Data-volume free space | 1.77 GiB | -0.32 GiB | 2026-12-16T18:40:44.825948+00:00 |
| Run charges | $101.3365 | +$2.0306 | 2026-12-16T18:40:44.840472+00:00 |
| Project charges | $159.8669 | +$2.0306 | 2026-12-16T18:40:44.840472+00:00 |
| Pending reservations | $2.7738 | +$2.4446 | 2026-12-16T18:40:44.840472+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34644,
      "partial": 28,
      "pending": 115,
      "blocked": 197,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 27
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101431,
      "non_data_references": 18623,
      "blocked": 305,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 435,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T18:39:28.995877+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 126524040853,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93425,
    "failed_tables": 484,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9392467883,
    "reused_parquet_tables": 8173,
    "running_tables": 2,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 2,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Resource admission: memory headroom 5838520320 bytes, next minimum 402653184; output headroom 16101376 bytes, next minimum 402653184; cache headroom 1366228992 bytes, next minimum 0; journal filesystem headroom 1366228992 bytes",
    "resource_deferred": 0,
    "disk_free_bytes": 1903099904,
    "available_bytes": 6931013632
  },
  "worker_checkpoint_utc": "2026-12-16T18:40:44.727719+00:00",
  "spending": {
    "run_usd": 101.3364639,
    "project_usd": 159.8669419,
    "project_pending_reservations_usd": 2.77375
  }
}
```
