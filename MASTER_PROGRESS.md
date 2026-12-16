# SubstanceNet master progress

## Parquet master

**State:** budget_blocked | **Observed UTC:** 2026-12-16T17:59:44.442526+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T17:58:42.512372+00:00.

**Workers:** 3 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: budget_blocked (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T17:58:42.998777+00:00) · running · 64 selected IDs

**Repair mode:** Solve blockers; **9 pending fixes** (switch at 15, resume at 5). Active workers: 3 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc at 2026-12-16T17:43:33.523851+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** BudgetExceeded: Request reservation $0.646920 exceeds the remaining allowance $0.618141.; Resource admission: memory headroom 5494763520 bytes, next minimum 402653184; output headroom 108175360 bytes, next minimum 402653184; cache headroom 1709719552 bytes, next minimum 0; journal filesystem headroom 1709719552 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc.

**Activity:** Converting eligible retained census tables across source families

**Issue:** BudgetExceeded: Request reservation $0.646920 exceeds the remaining allowance $0.618141.

**Budget:** $99.05 / $100 run; $157.58 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 481, 'open': 134}; queued conversions: 5.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T17:59:13.633703+00:00 (30.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T17:58:42.512372+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T17:58:42.512372+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T17:58:42.512372+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T17:58:42.512372+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T17:58:42.512372+00:00 |
| Validated batch tables | 101,514 | +3 | 2026-12-16T17:59:43.583307+00:00 |
| Output records | 9,384,872,178 | +855,831 | 2026-12-16T17:59:43.583307+00:00 |
| Accounted Parquet bytes | 116.87 GiB | +0.02 GiB | 2026-12-16T17:59:43.583307+00:00 |
| Failed batch tables | 567 | -6 | 2026-12-16T17:59:43.583307+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T17:59:43.583307+00:00 |
| Active conversion workers | 3 | +3 | 2026-12-16T17:59:43.583307+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T17:59:44.671600+00:00 |
| Returned repairs | 3 | -1 | 2026-12-16T17:59:44.671600+00:00 |
| Primary free space | 1.72 GiB | -0.08 GiB | 2026-12-16T17:59:44.442526+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T17:59:44.442526+00:00 |
| Run charges | $99.0527 | +$0.3565 | 2026-12-16T17:59:44.472199+00:00 |
| Project charges | $157.5832 | +$0.3565 | 2026-12-16T17:59:44.472199+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T17:59:44.472199+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34644,
      "partial": 27,
      "pending": 115,
      "blocked": 198,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 27
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101348,
      "non_data_references": 18623,
      "blocked": 388,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 435,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T17:58:42.512372+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 125487791532,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93341,
    "failed_tables": 567,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9384872178,
    "reused_parquet_tables": 8173,
    "running_tables": 3,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 3,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Resource admission: memory headroom 5494763520 bytes, next minimum 402653184; output headroom 108175360 bytes, next minimum 402653184; cache headroom 1709719552 bytes, next minimum 0; journal filesystem headroom 1709719552 bytes",
    "resource_deferred": 0,
    "disk_free_bytes": 2246590464,
    "available_bytes": 6718881792
  },
  "worker_checkpoint_utc": "2026-12-16T17:59:43.583307+00:00",
  "spending": {
    "run_usd": 99.05273389999999,
    "project_usd": 157.5832119,
    "project_pending_reservations_usd": 0.329125
  }
}
```
