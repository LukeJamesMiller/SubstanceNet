# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T21:58:39.825903+00:00

**File processing:** ~99.16% (34691/34984); measured 2026-12-16T21:58:15.524644+00:00.

**Workers:** 8 active / 8 requested. Engineering: 2 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T21:58:19.086656+00:00) · running · 12 selected IDs

**Repair mode:** Solve blockers; **11 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 2 repair.

**Fixes since previous report:** 1 integrated, 1 validated.

**Repair policy:** read directions revision f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264 at 2026-12-16T21:43:56.840249+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $129.33 / $180 run; $187.86 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 571, 'open': 49}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:53:39.546393+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,691 | +0 | 2026-12-16T21:58:15.524644+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T21:58:15.524644+00:00 |
| Partial source files | 34 | +12 | 2026-12-16T21:58:15.524644+00:00 |
| Blocked source files | 144 | -12 | 2026-12-16T21:58:15.524644+00:00 |
| File coverage | 99.16% | +0.0000 pp | 2026-12-16T21:58:15.524644+00:00 |
| Validated batch tables | 101,711 | +12 | 2026-12-16T21:58:38.766956+00:00 |
| Output records | 9,411,400,399 | +4,064,208 | 2026-12-16T21:58:38.766956+00:00 |
| Accounted Parquet bytes | 120.14 GiB | +0.10 GiB | 2026-12-16T21:58:38.766956+00:00 |
| Failed batch tables | 397 | -12 | 2026-12-16T21:58:38.766956+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T21:58:38.766956+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T21:58:38.766956+00:00 |
| Active repair agents | 2 | -1 | 2026-12-16T21:58:40.426716+00:00 |
| Returned repairs | 0 | +0 | 2026-12-16T21:58:40.426716+00:00 |
| Primary free space | 12.46 GiB | -0.21 GiB | 2026-12-16T21:58:39.825903+00:00 |
| Data-volume free space | 5.57 GiB | -0.00 GiB | 2026-12-16T21:58:39.825903+00:00 |
| Run charges | $129.3255 | +$2.5077 | 2026-12-16T21:58:39.864305+00:00 |
| Project charges | $187.8559 | +$2.5077 | 2026-12-16T21:58:39.864305+00:00 |
| Pending reservations | $2.3704 | +$0.6390 | 2026-12-16T21:58:39.864305+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 144,
      "catalog_asset_ids": 66605,
      "completed": 34691,
      "missing_reader_or_table_mapping": 16,
      "non_data_references": 31621,
      "partial": 34,
      "partial_with_blocked_tables": 21,
      "pending": 115,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 175,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18623,
      "pending": 428,
      "with_output_evidence": 101568,
      "without_matching_asset": 0
    },
    "completed_percent": 99.16,
    "as_of": "2026-12-16T21:58:15.524644+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 128995130330,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93538,
    "failed_tables": 397,
    "held_tables": 33,
    "known_batch_tables": 102149,
    "output_written_tables": 0,
    "pending_batch_tables": 8,
    "reader_work_remaining": null,
    "records_written": 9411400399,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 5984776192,
    "available_bytes": 7012499456
  },
  "worker_checkpoint_utc": "2026-12-16T21:58:38.766956+00:00",
  "spending": {
    "run_usd": 129.3254506,
    "project_usd": 187.8559286,
    "project_pending_reservations_usd": 2.37039
  }
}
```
