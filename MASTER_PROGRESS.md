# SubstanceNet master progress

## Parquet master

**State:** stopped | **Observed UTC:** 2026-12-16T18:10:56.104502+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T18:07:26.588856+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: stopped (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T18:07:26.617856+00:00) · returned · 54 selected IDs · validated 0, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc at 2026-12-16T17:43:33.523851+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** BudgetExceeded: Request reservation $0.583320 exceeds the remaining allowance $0.365014..

**Controller:** next-04.3-native-recovery; owner direction read: 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc.

**Activity:** Apply preview 08a4b1bb4150e58284459d1739eb38c7c850a010be064fb33bd17e6d7d06e106 for patch-b884245231e0375d61501e6835eefa16c2ddbe225d209ed8d0916d0e6edec374 after conversion.

**Issue:** BudgetExceeded: Request reservation $0.583320 exceeds the remaining allowance $0.365014.

**Budget:** $99.31 / $100 run; $157.84 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 508, 'open': 107}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T18:10:15.224947+00:00 (40.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Blocked source files | 197 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Validated batch tables | 101,594 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Output records | 9,391,326,775 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Accounted Parquet bytes | 117.82 GiB | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Failed batch tables | 490 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T18:10:56.104663+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T18:10:56.272123+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T18:10:56.272123+00:00 |
| Primary free space | 0.79 GiB | -0.00 GiB | 2026-12-16T18:10:56.104502+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-16T18:10:56.104502+00:00 |
| Run charges | $99.3059 | +$0.0000 | 2026-12-16T18:10:56.118043+00:00 |
| Project charges | $157.8363 | +$0.0000 | 2026-12-16T18:10:56.118043+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T18:10:56.118043+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34644,
      "partial": 28,
      "pending": 115,
      "blocked": 197,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 27
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101431,
      "non_data_references": 18623,
      "blocked": 305,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 435,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T18:07:26.588856+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 126507236560,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93421,
    "failed_tables": 490,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9391326775,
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
  "worker_checkpoint_utc": "2026-12-16T18:07:24.771498+00:00",
  "spending": {
    "run_usd": 99.3058611,
    "project_usd": 157.8363391,
    "project_pending_reservations_usd": 0.329125
  }
}
```
