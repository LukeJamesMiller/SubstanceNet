# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T23:52:52.944100+00:00

**File processing:** ~99.38% (34768/34984); measured 2026-12-16T23:45:43.422393+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T23:45:43.457499+00:00) · returned · 9 selected IDs · validated 9, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 2 repair.

**Fixes since previous report:** 1 integrated, 0 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Use measured cache-placement plan for row-47-table-68b5e62f779ece1b8e36b975; process workbook and JSON returns independently.

**Issue:** None reported

**Budget:** $163.16 / $180 run; $221.69 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 579, 'open': 46}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-16T23:47:52.470162+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,768 | not refreshed | 2026-12-16T23:45:43.422393+00:00 |
| Pending source files | 83 | not refreshed | 2026-12-16T23:45:43.422393+00:00 |
| Partial source files | 14 | not refreshed | 2026-12-16T23:45:43.422393+00:00 |
| Blocked source files | 119 | not refreshed | 2026-12-16T23:45:43.422393+00:00 |
| File coverage | 99.38% | not refreshed | 2026-12-16T23:45:43.422393+00:00 |
| Validated batch tables | 101,776 | not refreshed | 2026-12-16T23:45:38.903963+00:00 |
| Output records | 9,435,946,658 | not refreshed | 2026-12-16T23:45:38.903963+00:00 |
| Accounted Parquet bytes | 120.45 GiB | not refreshed | 2026-12-16T23:45:38.903963+00:00 |
| Failed batch tables | 380 | not refreshed | 2026-12-16T23:45:38.903963+00:00 |
| Held batch tables | 21 | not refreshed | 2026-12-16T23:45:38.903963+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T23:52:52.944671+00:00 |
| Active repair agents | 2 | +0 | 2026-12-16T23:52:53.292729+00:00 |
| Returned repairs | 1 | +0 | 2026-12-16T23:52:53.292729+00:00 |
| Primary free space | 6.77 GiB | -0.04 GiB | 2026-12-16T23:52:52.944100+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T23:52:52.944100+00:00 |
| Run charges | $163.1641 | +$1.9999 | 2026-12-16T23:52:52.967707+00:00 |
| Project charges | $221.6945 | +$1.9999 | 2026-12-16T23:52:52.967707+00:00 |
| Pending reservations | $0.3291 | -$0.9363 | 2026-12-16T23:52:52.967707+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34768,
      "partial": 14,
      "pending": 83,
      "blocked": 119,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 13
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101633,
      "non_data_references": 18655,
      "blocked": 142,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 364,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.38,
    "as_of": "2026-12-16T23:45:43.422393+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129328344858,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93603,
    "failed_tables": 380,
    "held_tables": 21,
    "known_batch_tables": 102177,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9435946658,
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
  "worker_checkpoint_utc": "2026-12-16T23:45:38.903963+00:00",
  "spending": {
    "run_usd": 163.1640578,
    "project_usd": 221.6945358,
    "project_pending_reservations_usd": 0.329125
  }
}
```
