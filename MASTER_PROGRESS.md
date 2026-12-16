# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T22:08:40.588338+00:00

**File processing:** ~99.24% (34719/34984); measured 2026-12-16T22:04:57.151445+00:00.

**Workers:** 2 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T22:07:44.483335+00:00) · running · dispatcher selection 

**Repair mode:** Solve blockers; **11 pending fixes** (switch at 15, resume at 5). Active workers: 2 conversion, 3 repair.

**Fixes since previous report:** 3 integrated, 2 validated.

**Repair policy:** read directions revision f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264 at 2026-12-16T21:43:56.840249+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $137.15 / $180 run; $195.68 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 572, 'open': 49}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T22:03:39.894453+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,719 | +16 | 2026-12-16T22:04:57.151445+00:00 |
| Pending source files | 103 | +0 | 2026-12-16T22:04:57.151445+00:00 |
| Partial source files | 22 | -12 | 2026-12-16T22:04:57.151445+00:00 |
| Blocked source files | 140 | -4 | 2026-12-16T22:04:57.151445+00:00 |
| File coverage | 99.24% | +0.0457 pp | 2026-12-16T22:04:57.151445+00:00 |
| Validated batch tables | 101,745 | +22 | 2026-12-16T22:08:35.563107+00:00 |
| Output records | 9,425,459,574 | +9,994,967 | 2026-12-16T22:08:35.563107+00:00 |
| Accounted Parquet bytes | 120.36 GiB | +0.13 GiB | 2026-12-16T22:08:35.563107+00:00 |
| Failed batch tables | 397 | +0 | 2026-12-16T22:08:35.563107+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T22:08:35.563107+00:00 |
| Active conversion workers | 2 | +2 | 2026-12-16T22:08:35.563107+00:00 |
| Active repair agents | 3 | +1 | 2026-12-16T22:08:40.881378+00:00 |
| Returned repairs | 0 | -1 | 2026-12-16T22:08:40.881378+00:00 |
| Primary free space | 10.38 GiB | -1.11 GiB | 2026-12-16T22:08:40.588338+00:00 |
| Data-volume free space | 5.57 GiB | -0.00 GiB | 2026-12-16T22:08:40.588338+00:00 |
| Run charges | $137.1500 | +$3.9622 | 2026-12-16T22:08:40.604217+00:00 |
| Project charges | $195.6805 | +$3.9622 | 2026-12-16T22:08:40.604217+00:00 |
| Pending reservations | $1.2679 | +$0.5550 | 2026-12-16T22:08:40.604217+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34719,
      "partial": 22,
      "pending": 103,
      "blocked": 140,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 21
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101584,
      "non_data_references": 18635,
      "blocked": 171,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 404,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.24,
    "as_of": "2026-12-16T22:04:57.151445+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129239319985,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93572,
    "failed_tables": 397,
    "held_tables": 33,
    "known_batch_tables": 102177,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9425459574,
    "reused_parquet_tables": 8173,
    "running_tables": 2,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 2,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 5981962240,
    "available_bytes": 6450302976
  },
  "worker_checkpoint_utc": "2026-12-16T22:08:35.563107+00:00",
  "spending": {
    "run_usd": 137.150016,
    "project_usd": 195.680494,
    "project_pending_reservations_usd": 1.267885
  }
}
```
