# SubstanceNet master progress

## Parquet master

**State:** budget_blocked | **Observed UTC:** 2026-12-17T00:34:32.392901+00:00

**File processing:** ~99.67% (34870/34984); measured 2026-12-17T00:22:25.154740+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: budget_blocked (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T00:22:25.191109+00:00) · returned · 14 selected IDs · validated 0, failed 14, held 0, interrupted 0

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** BudgetExceeded: Request reservation $0.447360 exceeds the remaining allowance $0.353919..

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Apply the installed metadata reader to other matching JSON failures, then review ACS access work.

**Issue:** BudgetExceeded: Request reservation $0.447360 exceeds the remaining allowance $0.353919.

**Budget:** $179.32 / $180 run; $237.85 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 591, 'open': 35}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T00:29:32.407989+00:00 (300.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,870 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Pending source files | 73 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Partial source files | 5 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Blocked source files | 36 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| File coverage | 99.67% | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Validated batch tables | 101,885 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Output records | 9,438,568,265 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Accounted Parquet bytes | 120.53 GiB | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Failed batch tables | 281 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Held batch tables | 21 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-17T00:34:32.393100+00:00 |
| Active repair agents | 0 | +0 | 2026-12-17T00:34:32.590191+00:00 |
| Returned repairs | 0 | +0 | 2026-12-17T00:34:32.590191+00:00 |
| Primary free space | 2.79 GiB | -0.00 GiB | 2026-12-17T00:34:32.392901+00:00 |
| Data-volume free space | 4.97 GiB | +0.00 GiB | 2026-12-17T00:34:32.392901+00:00 |
| Run charges | $179.3170 | +$0.0000 | 2026-12-17T00:34:32.411683+00:00 |
| Project charges | $237.8474 | +$0.0000 | 2026-12-17T00:34:32.411683+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-17T00:34:32.411683+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34870,
      "partial": 5,
      "pending": 73,
      "blocked": 36,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 4
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101742,
      "non_data_references": 18655,
      "blocked": 43,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 354,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.67,
    "as_of": "2026-12-17T00:22:25.154740+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129422076321,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93712,
    "failed_tables": 281,
    "held_tables": 21,
    "known_batch_tables": 102187,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9438568265,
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
  "worker_checkpoint_utc": "2026-12-17T00:22:22.774477+00:00",
  "spending": {
    "run_usd": 179.3169562,
    "project_usd": 237.8474342,
    "project_pending_reservations_usd": 0.329125
  }
}
```
