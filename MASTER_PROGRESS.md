# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-17T00:17:54.959246+00:00

**File processing:** ~99.57% (34834/34984); measured 2026-12-17T00:15:30.386559+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T00:17:46.502558+00:00) · running · 1 selected IDs

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 2 integrated, 2 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Indexing retained validated output references.

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Indexing retained validated output references

**Issue:** Indexing retained validated output references

**Budget:** $176.66 / $180 run; $235.19 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 590, 'open': 36}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T00:12:54.351712+00:00 (300.6s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,834 | +4 | 2026-12-17T00:15:30.386559+00:00 |
| Pending source files | 73 | +0 | 2026-12-17T00:15:30.386559+00:00 |
| Partial source files | 5 | -2 | 2026-12-17T00:15:30.386559+00:00 |
| Blocked source files | 72 | -2 | 2026-12-17T00:15:30.386559+00:00 |
| File coverage | 99.57% | +0.0114 pp | 2026-12-17T00:15:30.386559+00:00 |
| Validated batch tables | 101,849 | +5 | 2026-12-17T00:17:54.293161+00:00 |
| Output records | 9,438,568,229 | +5 | 2026-12-17T00:17:54.293161+00:00 |
| Accounted Parquet bytes | 120.50 GiB | +0.00 GiB | 2026-12-17T00:17:54.293161+00:00 |
| Failed batch tables | 317 | -5 | 2026-12-17T00:17:54.293161+00:00 |
| Held batch tables | 21 | +0 | 2026-12-17T00:17:54.293161+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-17T00:17:54.293161+00:00 |
| Active repair agents | 1 | -1 | 2026-12-17T00:17:55.171845+00:00 |
| Returned repairs | 0 | -1 | 2026-12-17T00:17:55.171845+00:00 |
| Primary free space | 3.63 GiB | -1.67 GiB | 2026-12-17T00:17:54.959246+00:00 |
| Data-volume free space | 5.20 GiB | -0.01 GiB | 2026-12-17T00:17:54.959246+00:00 |
| Run charges | $176.6553 | +$2.1944 | 2026-12-17T00:17:54.980255+00:00 |
| Project charges | $235.1858 | +$2.1944 | 2026-12-17T00:17:54.980255+00:00 |
| Pending reservations | $1.5766 | +$0.4632 | 2026-12-17T00:17:54.980255+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34834,
      "partial": 5,
      "pending": 73,
      "blocked": 72,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 4
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101706,
      "non_data_references": 18655,
      "blocked": 79,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 354,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.57,
    "as_of": "2026-12-17T00:15:30.386559+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129385808896,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93676,
    "failed_tables": 317,
    "held_tables": 21,
    "known_batch_tables": 102187,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9438568229,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Indexing retained validated output references",
    "resource_deferred": null,
    "disk_free_bytes": 5587189760,
    "available_bytes": 7288836096
  },
  "worker_checkpoint_utc": "2026-12-17T00:17:54.293161+00:00",
  "spending": {
    "run_usd": 176.6553169,
    "project_usd": 235.1857949,
    "project_pending_reservations_usd": 1.576635
  }
}
```
