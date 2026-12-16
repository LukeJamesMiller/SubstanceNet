# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T08:07:14.724834+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T08:02:17.630758+00:00.

**Workers:** 6 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **18 pending fixes** (switch at 15, resume at 5). Active workers: 6 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565 at 2026-12-16T07:46:53.374003+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $81.91 / $100 run; $140.44 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 246, 'open': 365}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T08:02:14.438446+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T08:02:17.630758+00:00 |
| Validated batch tables | 101,282 | +58 | 2026-12-16T08:07:13.867037+00:00 |
| Output records | 9,318,703,482 | +16,513,818 | 2026-12-16T08:07:13.867037+00:00 |
| Accounted Parquet bytes | 108.86 GiB | +2.28 GiB | 2026-12-16T08:07:13.867037+00:00 |
| Failed batch tables | 803 | -56 | 2026-12-16T08:07:13.867037+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T08:07:13.867037+00:00 |
| Active conversion workers | 6 | -2 | 2026-12-16T08:07:13.867037+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T08:07:15.061165+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T08:07:15.061165+00:00 |
| Primary free space | 20.68 GiB | -2.43 GiB | 2026-12-16T08:07:14.724834+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T08:07:14.724834+00:00 |
| Run charges | $81.9108 | +$0.5944 | 2026-12-16T08:07:14.750487+00:00 |
| Project charges | $140.4413 | +$0.5944 | 2026-12-16T08:07:14.750487+00:00 |
| Pending reservations | $0.7939 | +$0.4648 | 2026-12-16T08:07:14.750487+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34643,
      "partial": 28,
      "pending": 115,
      "blocked": 198,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 28
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101061,
      "non_data_references": 18623,
      "blocked": 674,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 436,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T08:02:17.630758+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 116885187005,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93109,
    "failed_tables": 803,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9318703482,
    "reused_parquet_tables": 8173,
    "running_tables": 6,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 6,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 2244591616,
    "available_bytes": 6318477312
  },
  "worker_checkpoint_utc": "2026-12-16T08:07:13.867037+00:00",
  "spending": {
    "run_usd": 81.9108403,
    "project_usd": 140.4413183,
    "project_pending_reservations_usd": 0.7939499999999999
  }
}
```
