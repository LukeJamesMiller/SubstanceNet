# SubstanceNet master progress

## Parquet master

**State:** budget_blocked | **Observed UTC:** 2026-12-17T01:41:32.199261+00:00

**File processing:** ~99.75% (34897/34984); measured 2026-12-17T01:40:16.369001+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: budget_blocked (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T01:40:16.408797+00:00) · returned · 16 selected IDs · validated 16, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **7 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** BudgetExceeded: Unresolved exposure $2.712845 plus new reservation $2.382420 exceeds recovery limit $5.000000. Pending liabilities retained..

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Read the 16 outcomes and remaining output headroom before admitting more ACS sequences. No separate reader investigation is needed for this batch.

**Issue:** BudgetExceeded: Unresolved exposure $2.712845 plus new reservation $2.382420 exceeds recovery limit $5.000000. Pending liabilities retained.

**Budget:** $203.19 / $210 run; $261.72 / $270 project.

**Unresolved request exposure:** $2.71.

**Engineering problems:** {'resolved': 612, 'open': 14}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T01:40:59.268278+00:00 (32.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,897 | not refreshed | 2026-12-17T01:40:16.369001+00:00 |
| Pending source files | 72 | not refreshed | 2026-12-17T01:40:16.369001+00:00 |
| Partial source files | 3 | not refreshed | 2026-12-17T01:40:16.369001+00:00 |
| Blocked source files | 12 | not refreshed | 2026-12-17T01:40:16.369001+00:00 |
| File coverage | 99.75% | not refreshed | 2026-12-17T01:40:16.369001+00:00 |
| Validated batch tables | 101,940 | not refreshed | 2026-12-17T01:40:10.349168+00:00 |
| Output records | 9,444,594,968 | not refreshed | 2026-12-17T01:40:10.349168+00:00 |
| Accounted Parquet bytes | 121.47 GiB | not refreshed | 2026-12-17T01:40:10.349168+00:00 |
| Failed batch tables | 248 | not refreshed | 2026-12-17T01:40:10.349168+00:00 |
| Held batch tables | 20 | not refreshed | 2026-12-17T01:40:10.349168+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-17T01:41:32.199446+00:00 |
| Active repair agents | 0 | +0 | 2026-12-17T01:41:32.457289+00:00 |
| Returned repairs | 0 | +0 | 2026-12-17T01:41:32.457289+00:00 |
| Primary free space | 8.49 GiB | -0.00 GiB | 2026-12-17T01:41:32.199261+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-17T01:41:32.199261+00:00 |
| Run charges | $203.1863 | +$0.6947 | 2026-12-17T01:41:32.219611+00:00 |
| Project charges | $261.7168 | +$0.6947 | 2026-12-17T01:41:32.219611+00:00 |
| Pending reservations | $2.7128 | -$1.1212 | 2026-12-17T01:41:32.219611+00:00 |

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
      "with_output_evidence": 101797,
      "non_data_references": 18655,
      "blocked": 9,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 333,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.75,
    "as_of": "2026-12-17T01:40:16.369001+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 130422654628,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93767,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102208,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9444594968,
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
  "worker_checkpoint_utc": "2026-12-17T01:40:10.349168+00:00",
  "spending": {
    "run_usd": 203.1863272,
    "project_usd": 261.7168052,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
