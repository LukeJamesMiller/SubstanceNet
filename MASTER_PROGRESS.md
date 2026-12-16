# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T21:43:38.316194+00:00

**File processing:** ~99.16% (34690/34984); measured 2026-12-16T21:39:37.917746+00:00.

**Workers:** 8 active / 8 requested. Engineering: 2 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T21:43:09.783725+00:00) · running · 16 selected IDs

**Repair mode:** Solve blockers; **11 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 2 repair.

**Fixes since previous report:** 1 integrated, 1 validated.

**Repair policy:** read directions revision 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b at 2026-12-16T21:16:55.443322+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $120.93 / $130 run; $179.46 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 569, 'open': 51}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:38:38.131669+00:00 (300.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,690 | +9 | 2026-12-16T21:39:37.917746+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T21:39:37.917746+00:00 |
| Partial source files | 22 | -5 | 2026-12-16T21:39:37.917746+00:00 |
| Blocked source files | 157 | -4 | 2026-12-16T21:39:37.917746+00:00 |
| File coverage | 99.16% | +0.0257 pp | 2026-12-16T21:39:37.917746+00:00 |
| Validated batch tables | 101,691 | +25 | 2026-12-16T21:43:29.317389+00:00 |
| Output records | 9,407,336,103 | +105 | 2026-12-16T21:43:29.317389+00:00 |
| Accounted Parquet bytes | 120.03 GiB | +0.00 GiB | 2026-12-16T21:43:29.317389+00:00 |
| Failed batch tables | 409 | -16 | 2026-12-16T21:43:29.317389+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T21:43:29.317389+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T21:43:29.317389+00:00 |
| Active repair agents | 2 | +1 | 2026-12-16T21:43:38.505205+00:00 |
| Returned repairs | 0 | -1 | 2026-12-16T21:43:38.505205+00:00 |
| Primary free space | 12.75 GiB | -0.03 GiB | 2026-12-16T21:43:38.316194+00:00 |
| Data-volume free space | 5.57 GiB | -0.00 GiB | 2026-12-16T21:43:38.316194+00:00 |
| Run charges | $120.9294 | +$1.6789 | 2026-12-16T21:43:38.331936+00:00 |
| Project charges | $179.4599 | +$1.6789 | 2026-12-16T21:43:38.331936+00:00 |
| Pending reservations | $0.9983 | -$0.8014 | 2026-12-16T21:43:38.331936+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34690,
      "partial": 22,
      "pending": 115,
      "blocked": 157,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 16,
      "partial_with_blocked_tables": 21
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101540,
      "non_data_references": 18623,
      "blocked": 203,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 428,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.16,
    "as_of": "2026-12-16T21:39:37.917746+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 128885949599,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93518,
    "failed_tables": 409,
    "held_tables": 33,
    "known_batch_tables": 102141,
    "output_written_tables": 0,
    "pending_batch_tables": 8,
    "reader_work_remaining": null,
    "records_written": 9407336103,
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
    "disk_free_bytes": 5983989760,
    "available_bytes": 6823546880
  },
  "worker_checkpoint_utc": "2026-12-16T21:43:29.317389+00:00",
  "spending": {
    "run_usd": 120.9294173,
    "project_usd": 179.4598953,
    "project_pending_reservations_usd": 0.9983200000000001
  }
}
```
