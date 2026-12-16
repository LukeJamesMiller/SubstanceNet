# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T22:44:13.992654+00:00

**File processing:** ~99.24% (34719/34984); measured 2026-12-16T22:08:50.103971+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 2 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T22:08:50.137373+00:00) · returned · dispatcher selection  · validated 20, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **14 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 93a5d381087ac8e6d4d5445f312345574713ccf64e5a9d845093bffd9ce839c2 at 2026-12-16T22:43:29.574363+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 93a5d381087ac8e6d4d5445f312345574713ccf64e5a9d845093bffd9ce839c2.

**Activity:** Review the ACS and row-37 reader returns and run eligible original tasks.

**Issue:** None reported

**Budget:** $152.65 / $180 run; $211.18 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 572, 'open': 50}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T22:39:13.217334+00:00 (300.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,719 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Pending source files | 83 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Partial source files | 42 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Blocked source files | 140 | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| File coverage | 99.24% | not refreshed | 2026-12-16T22:08:50.103971+00:00 |
| Validated batch tables | 101,747 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Output records | 9,429,711,068 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Accounted Parquet bytes | 120.41 GiB | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Failed batch tables | 397 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T22:08:47.730605+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T22:44:13.992888+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T22:44:14.175148+00:00 |
| Returned repairs | 2 | +1 | 2026-12-16T22:44:14.175148+00:00 |
| Primary free space | 9.51 GiB | -0.00 GiB | 2026-12-16T22:44:13.992654+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T22:44:13.992654+00:00 |
| Run charges | $152.6460 | +$1.3965 | 2026-12-16T22:44:14.016337+00:00 |
| Project charges | $211.1765 | +$1.3965 | 2026-12-16T22:44:14.016337+00:00 |
| Pending reservations | $1.0939 | +$0.2530 | 2026-12-16T22:44:14.016337+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34719,
      "partial": 42,
      "pending": 83,
      "blocked": 140,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 21
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101604,
      "non_data_references": 18635,
      "blocked": 171,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 384,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.24,
    "as_of": "2026-12-16T22:08:50.103971+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129287805303,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93574,
    "failed_tables": 397,
    "held_tables": 33,
    "known_batch_tables": 102177,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9429711068,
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
  "worker_checkpoint_utc": "2026-12-16T22:08:47.730605+00:00",
  "spending": {
    "run_usd": 152.6460472,
    "project_usd": 211.1765252,
    "project_pending_reservations_usd": 1.093905
  }
}
```

[16 December shutdown report](MASTER_SHUTDOWN.md)
