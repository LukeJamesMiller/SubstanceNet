# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-17T01:30:58.268138+00:00

**File processing:** ~99.75% (34897/34984); measured 2026-12-17T01:08:47.753669+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Repair mode:** Solve blockers; **7 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Use the measured placement result to admit exact ACS originals or document the remaining shortfall.

**Issue:** None reported

**Budget:** $196.49 / $210 run; $255.02 / $270 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 612, 'open': 14}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T01:26:01.338338+00:00 (296.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,897 | not refreshed | 2026-12-17T01:08:47.753669+00:00 |
| Pending source files | 73 | not refreshed | 2026-12-17T01:08:47.753669+00:00 |
| Partial source files | 2 | not refreshed | 2026-12-17T01:08:47.753669+00:00 |
| Blocked source files | 12 | not refreshed | 2026-12-17T01:08:47.753669+00:00 |
| File coverage | 99.75% | not refreshed | 2026-12-17T01:08:47.753669+00:00 |
| Validated batch tables | 101,919 | not refreshed | 2026-12-17T01:08:44.158941+00:00 |
| Output records | 9,438,616,016 | not refreshed | 2026-12-17T01:08:44.158941+00:00 |
| Accounted Parquet bytes | 120.54 GiB | not refreshed | 2026-12-17T01:08:44.158941+00:00 |
| Failed batch tables | 248 | not refreshed | 2026-12-17T01:08:44.158941+00:00 |
| Held batch tables | 20 | not refreshed | 2026-12-17T01:08:44.158941+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-17T01:30:58.268326+00:00 |
| Active repair agents | 0 | +0 | 2026-12-17T01:30:58.486127+00:00 |
| Returned repairs | 0 | +0 | 2026-12-17T01:30:58.486127+00:00 |
| Primary free space | 9.44 GiB | +8.78 GiB | 2026-12-17T01:30:58.268138+00:00 |
| Data-volume free space | 2.20 GiB | -2.77 GiB | 2026-12-17T01:30:58.268138+00:00 |
| Run charges | $196.4941 | +$2.7062 | 2026-12-17T01:30:58.287636+00:00 |
| Project charges | $255.0246 | +$2.7062 | 2026-12-17T01:30:58.287636+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-17T01:30:58.287636+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 12,
      "catalog_asset_ids": 66605,
      "completed": 34897,
      "missing_reader_or_table_mapping": 12,
      "non_data_references": 31621,
      "partial": 2,
      "partial_with_blocked_tables": 1,
      "pending": 73,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 9,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18655,
      "pending": 354,
      "with_output_evidence": 101776,
      "without_matching_asset": 0
    },
    "completed_percent": 99.75,
    "as_of": "2026-12-17T01:08:47.753669+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129425120713,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93746,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102187,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9438616016,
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
  "worker_checkpoint_utc": "2026-12-17T01:08:44.158941+00:00",
  "spending": {
    "run_usd": 196.4940732,
    "project_usd": 255.0245512,
    "project_pending_reservations_usd": 0.329125
  }
}
```
