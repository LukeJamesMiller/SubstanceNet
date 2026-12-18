# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-18T19:27:00.332649+00:00

**File processing:** ~99.75% (34897/34984); measured 2026-12-18T19:25:50.169309+00:00.

**Workers:** 8 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: waiting_for_work (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-18T19:26:33.347122+00:00) · running · 16 selected IDs

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 1 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $205.66 / $210 run; $264.19 / $270 project.

**Unresolved request exposure:** $2.71.

**Engineering problems:** {'resolved': 613, 'open': 39}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T19:22:04.344647+00:00 (296.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,897 | +0 | 2026-12-18T19:25:50.169309+00:00 |
| Pending source files | 72 | +0 | 2026-12-18T19:25:50.169309+00:00 |
| Partial source files | 3 | +0 | 2026-12-18T19:25:50.169309+00:00 |
| Blocked source files | 12 | +0 | 2026-12-18T19:25:50.169309+00:00 |
| File coverage | 99.75% | +0.0000 pp | 2026-12-18T19:25:50.169309+00:00 |
| Validated batch tables | 101,951 | +11 | 2026-12-18T19:27:00.149447+00:00 |
| Output records | 9,447,726,800 | +3,131,832 | 2026-12-18T19:27:00.149447+00:00 |
| Accounted Parquet bytes | 122.04 GiB | +0.58 GiB | 2026-12-18T19:27:00.149447+00:00 |
| Failed batch tables | 248 | +0 | 2026-12-18T19:27:00.149447+00:00 |
| Held batch tables | 20 | +0 | 2026-12-18T19:27:00.149447+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-18T19:27:00.149447+00:00 |
| Active repair agents | 0 | +0 | 2026-12-18T19:27:01.063516+00:00 |
| Returned repairs | 0 | +0 | 2026-12-18T19:27:01.063516+00:00 |
| Primary free space | 7.82 GiB | -0.61 GiB | 2026-12-18T19:27:00.332649+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-18T19:27:00.332649+00:00 |
| Run charges | $205.6583 | +$2.4719 | 2026-12-18T19:27:00.373686+00:00 |
| Project charges | $264.1887 | +$2.4719 | 2026-12-18T19:27:00.373686+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-18T19:27:00.373686+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34897,
      "partial": 3,
      "pending": 72,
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
      "with_output_evidence": 101808,
      "non_data_references": 18655,
      "blocked": 9,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 322,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.75,
    "as_of": "2026-12-18T19:25:50.169309+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 131043931027,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93778,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102227,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9447726800,
    "reused_parquet_tables": 8173,
    "running_tables": 8,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 2248626176,
    "available_bytes": 5509644288
  },
  "worker_checkpoint_utc": "2026-12-18T19:27:00.149447+00:00",
  "spending": {
    "run_usd": 205.6582512,
    "project_usd": 264.1887292,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
