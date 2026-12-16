# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T18:38:42.960553+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T18:07:26.588856+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T18:38:22.495317+00:00) · running · 49 selected IDs

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176 at 2026-12-16T18:38:13.884070+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Resource admission: memory headroom 6639894528 bytes, next minimum 402653184; output headroom 313290752 bytes, next minimum 402653184; cache headroom 1709875200 bytes, next minimum 0; journal filesystem headroom 1709875200 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176.

**Activity:** Converting eligible retained census tables across source families

**Issue:** Resource admission: memory headroom 6639894528 bytes, next minimum 402653184; output headroom 313290752 bytes, next minimum 402653184; cache headroom 1709875200 bytes, next minimum 0; journal filesystem headroom 1709875200 bytes

**Budget:** $99.73 / $130 run; $158.26 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 508, 'open': 107}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T18:10:56.104502+00:00 (1666.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Blocked source files | 197 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Validated batch tables | 101,594 | +0 | 2026-12-16T18:38:41.814808+00:00 |
| Output records | 9,391,326,775 | +0 | 2026-12-16T18:38:41.814808+00:00 |
| Accounted Parquet bytes | 117.82 GiB | +0.00 GiB | 2026-12-16T18:38:41.814808+00:00 |
| Failed batch tables | 490 | +0 | 2026-12-16T18:38:41.814808+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T18:38:41.814808+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T18:38:41.814808+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T18:38:43.132376+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T18:38:43.132376+00:00 |
| Primary free space | 0.79 GiB | -0.00 GiB | 2026-12-16T18:38:42.960553+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T18:38:42.960553+00:00 |
| Run charges | $99.7299 | +$0.4241 | 2026-12-16T18:38:42.974784+00:00 |
| Project charges | $158.2604 | +$0.4241 | 2026-12-16T18:38:42.974784+00:00 |
| Pending reservations | $1.2826 | +$0.9535 | 2026-12-16T18:38:42.974784+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 197,
      "catalog_asset_ids": 66605,
      "completed": 34644,
      "missing_reader_or_table_mapping": 25,
      "non_data_references": 31621,
      "partial": 28,
      "partial_with_blocked_tables": 27,
      "pending": 115,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 305,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 9,
      "non_data_references": 18623,
      "pending": 435,
      "with_output_evidence": 101431,
      "without_matching_asset": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T18:07:26.588856+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 126507236560,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93421,
    "failed_tables": 490,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9391326775,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Resource admission: memory headroom 6639894528 bytes, next minimum 402653184; output headroom 313290752 bytes, next minimum 402653184; cache headroom 1709875200 bytes, next minimum 0; journal filesystem headroom 1709875200 bytes",
    "resource_deferred": 48,
    "disk_free_bytes": 2246746112,
    "available_bytes": 7176765440
  },
  "worker_checkpoint_utc": "2026-12-16T18:38:41.814808+00:00",
  "spending": {
    "run_usd": 99.7299263,
    "project_usd": 158.2604043,
    "project_pending_reservations_usd": 1.282605
  }
}
```
