# SubstanceNet master progress

## Parquet master

**State:** waiting_for_owner | **Observed UTC:** 2026-12-16T23:35:23.436892+00:00

**File processing:** ~99.24% (34719/34984); measured 2026-12-16T22:08:50.103971+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 2 returned; supervisor: waiting_for_owner (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Repair mode:** Solve blockers; **12 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 2 validated.

**Repair policy:** read directions revision 1a3c7806d495fe6a67086c1d8f0d7378db30586878715401f99b79a0c12e64b1 at 2026-12-16T23:23:33.204793+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Owner-directed shutdown remains in effect pending explicit resumption. The stopped checkpoint confirms no workers active. No conversion, repair, or map refresh started. Preserve the returned row-37 reader and interrupted ACS work for review on resumption..

**Controller:** next-04.3-native-recovery; owner direction read: 1a3c7806d495fe6a67086c1d8f0d7378db30586878715401f99b79a0c12e64b1.

**Activity:** Review the ACS and row-37 reader returns and run eligible original tasks.

**Issue:** Owner-directed shutdown remains in effect pending explicit resumption. The stopped checkpoint confirms no workers active. No conversion, repair, or map refresh started. Preserve the returned row-37 reader and interrupted ACS work for review on resumption.

**Budget:** $153.17 / $180 run; $211.70 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 576, 'open': 46}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-16T22:45:34.657352+00:00 (2988.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,719 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Pending source files | 83 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Partial source files | 42 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Blocked source files | 140 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| File coverage | 99.24% | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Validated batch tables | 101,747 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Output records | 9,429,711,068 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Accounted Parquet bytes | 120.41 GiB | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Failed batch tables | 397 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T23:35:23.437131+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T23:35:23.638968+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T23:35:23.638968+00:00 |
| Primary free space | 9.51 GiB | -0.00 GiB | 2026-12-16T23:35:23.436892+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T23:35:23.436892+00:00 |
| Run charges | $153.1682 | +$0.3047 | 2026-12-16T23:35:23.459144+00:00 |
| Project charges | $211.6987 | +$0.3047 | 2026-12-16T23:35:23.459144+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T23:35:23.459144+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 140,
      "catalog_asset_ids": 66605,
      "completed": 34719,
      "missing_reader_or_table_mapping": 12,
      "non_data_references": 31621,
      "partial": 42,
      "partial_with_blocked_tables": 21,
      "pending": 83,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 171,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18635,
      "pending": 384,
      "with_output_evidence": 101604,
      "without_matching_asset": 0
    },
    "completed_percent": 99.24,
    "as_of": "2026-12-16T22:08:50.103971+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129287805303,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93574,
    "failed_tables": 397,
    "held_tables": 33,
    "known_batch_tables": 102177,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9429711068,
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
  "worker_checkpoint_utc": "2026-12-16T22:08:47.730605+00:00",
  "spending": {
    "run_usd": 153.1682256,
    "project_usd": 211.6987036,
    "project_pending_reservations_usd": 0.329125
  }
}
```
