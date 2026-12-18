# SubstanceNet master progress

## Parquet master

**State:** conversion_attention | **Observed UTC:** 2026-12-18T21:12:49.306713+00:00

**File processing:** ~99.89% (34944/34984); measured 2026-12-18T21:12:45.866495+00:00.

**Workers:** 0 active / 8 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-18T21:12:45.905850+00:00) · returned · dispatcher selection  · validated 81, failed 0, held 0, interrupted 0, 2 pilots, 5 spot checks, 0 mismatches

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** conversion_attention

**Issue:** None reported

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 626, 'open': 26}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T21:09:12.445509+00:00 (216.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,944 | +1 | 2026-12-18T21:12:45.866495+00:00 |
| Pending source files | 26 | +0 | 2026-12-18T21:12:45.866495+00:00 |
| Partial source files | 2 | -1 | 2026-12-18T21:12:45.866495+00:00 |
| Blocked source files | 12 | +0 | 2026-12-18T21:12:45.866495+00:00 |
| File coverage | 99.89% | +0.0029 pp | 2026-12-18T21:12:45.866495+00:00 |
| Validated batch tables | 102,233 | +22 | 2026-12-18T21:12:41.731327+00:00 |
| Output records | 9,513,263,544 | +6,263,664 | 2026-12-18T21:12:41.731327+00:00 |
| Accounted Parquet bytes | 134.39 GiB | +1.93 GiB | 2026-12-18T21:12:41.731327+00:00 |
| Failed batch tables | 248 | +0 | 2026-12-18T21:12:41.731327+00:00 |
| Held batch tables | 20 | +0 | 2026-12-18T21:12:41.731327+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-18T21:12:49.306922+00:00 |
| Active repair agents | 0 | +0 | 2026-12-18T21:12:49.447000+00:00 |
| Returned repairs | 0 | +0 | 2026-12-18T21:12:49.447000+00:00 |
| Primary free space | 7.79 GiB | -1.59 GiB | 2026-12-18T21:12:49.306713+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-18T21:12:49.306713+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-18T21:12:49.326694+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-18T21:12:49.326694+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-18T21:12:49.326694+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34944,
      "partial": 2,
      "pending": 26,
      "blocked": 12,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 1
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 102090,
      "non_data_references": 18655,
      "blocked": 9,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 40,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.89,
    "as_of": "2026-12-18T21:12:45.866495+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 144299520478,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 94060,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102501,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9513263544,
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
  "worker_checkpoint_utc": "2026-12-18T21:12:41.731327+00:00",
  "spending": {
    "run_usd": 205.8233808,
    "project_usd": 264.3538588,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
