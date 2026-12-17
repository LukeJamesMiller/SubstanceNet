# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-17T00:02:53.436653+00:00

**File processing:** ~99.49% (34807/34984); measured 2026-12-17T00:02:36.778304+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T00:02:42.336388+00:00) · running · 7 selected IDs

**Repair mode:** Solve blockers; **9 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 2 repair.

**Fixes since previous report:** 2 integrated, 3 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Indexing retained validated output references.

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Indexing retained validated output references

**Issue:** Indexing retained validated output references

**Budget:** $168.69 / $180 run; $227.22 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 583, 'open': 42}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-16T23:57:53.135809+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,807 | +15 | 2026-12-17T00:02:36.778304+00:00 |
| Pending source files | 73 | +0 | 2026-12-17T00:02:36.778304+00:00 |
| Partial source files | 14 | +0 | 2026-12-17T00:02:36.778304+00:00 |
| Blocked source files | 90 | -15 | 2026-12-17T00:02:36.778304+00:00 |
| File coverage | 99.49% | +0.0429 pp | 2026-12-17T00:02:36.778304+00:00 |
| Validated batch tables | 101,815 | +14 | 2026-12-17T00:02:53.387607+00:00 |
| Output records | 9,438,567,578 | +2,587,810 | 2026-12-17T00:02:53.387607+00:00 |
| Accounted Parquet bytes | 120.50 GiB | +0.05 GiB | 2026-12-17T00:02:53.387607+00:00 |
| Failed batch tables | 351 | -8 | 2026-12-17T00:02:53.387607+00:00 |
| Held batch tables | 21 | +0 | 2026-12-17T00:02:53.387607+00:00 |
| Active conversion workers | 0 | -7 | 2026-12-17T00:02:53.387607+00:00 |
| Active repair agents | 2 | +1 | 2026-12-17T00:02:53.637162+00:00 |
| Returned repairs | 1 | +0 | 2026-12-17T00:02:53.637162+00:00 |
| Primary free space | 5.48 GiB | -0.86 GiB | 2026-12-17T00:02:53.436653+00:00 |
| Data-volume free space | 5.21 GiB | -0.36 GiB | 2026-12-17T00:02:53.436653+00:00 |
| Run charges | $168.6905 | +$2.6340 | 2026-12-17T00:02:53.465392+00:00 |
| Project charges | $227.2210 | +$2.6340 | 2026-12-17T00:02:53.465392+00:00 |
| Pending reservations | $2.9352 | +$2.6061 | 2026-12-17T00:02:53.465392+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 90,
      "catalog_asset_ids": 66605,
      "completed": 34807,
      "missing_reader_or_table_mapping": 12,
      "non_data_references": 31621,
      "partial": 14,
      "partial_with_blocked_tables": 13,
      "pending": 73,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 113,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18655,
      "pending": 354,
      "with_output_evidence": 101672,
      "without_matching_asset": 0
    },
    "completed_percent": 99.49,
    "as_of": "2026-12-17T00:02:36.778304+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129384736428,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93642,
    "failed_tables": 351,
    "held_tables": 21,
    "known_batch_tables": 102187,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9438567578,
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
    "disk_free_bytes": 5595992064,
    "available_bytes": 7317315584
  },
  "worker_checkpoint_utc": "2026-12-17T00:02:53.387607+00:00",
  "spending": {
    "run_usd": 168.6904899,
    "project_usd": 227.2209679,
    "project_pending_reservations_usd": 2.93519
  }
}
```
