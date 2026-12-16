# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T22:03:39.894453+00:00

**File processing:** ~99.2% (34703/34984); measured 2026-12-16T21:59:08.677965+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T21:59:08.710873+00:00) · returned · 12 selected IDs · validated 12, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **12 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 2 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264 at 2026-12-16T21:43:56.840249+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264.

**Activity:** Check SAHIE archive links, native field trace, and file completion against exact original scopes.

**Issue:** None reported

**Budget:** $133.19 / $180 run; $191.72 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 571, 'open': 50}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:58:39.825903+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,703 | +12 | 2026-12-16T21:59:08.677965+00:00 |
| Pending source files | 103 | -12 | 2026-12-16T21:59:08.677965+00:00 |
| Partial source files | 34 | +0 | 2026-12-16T21:59:08.677965+00:00 |
| Blocked source files | 144 | +0 | 2026-12-16T21:59:08.677965+00:00 |
| File coverage | 99.20% | +0.0343 pp | 2026-12-16T21:59:08.677965+00:00 |
| Validated batch tables | 101,723 | +12 | 2026-12-16T21:59:06.319491+00:00 |
| Output records | 9,415,464,607 | +4,064,208 | 2026-12-16T21:59:06.319491+00:00 |
| Accounted Parquet bytes | 120.24 GiB | +0.10 GiB | 2026-12-16T21:59:06.319491+00:00 |
| Failed batch tables | 397 | +0 | 2026-12-16T21:59:06.319491+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T21:59:06.319491+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-16T22:03:39.894650+00:00 |
| Active repair agents | 2 | +0 | 2026-12-16T22:03:40.095856+00:00 |
| Returned repairs | 1 | +1 | 2026-12-16T22:03:40.095856+00:00 |
| Primary free space | 11.49 GiB | -0.97 GiB | 2026-12-16T22:03:39.894453+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T22:03:39.894453+00:00 |
| Run charges | $133.1878 | +$3.8623 | 2026-12-16T22:03:39.912686+00:00 |
| Project charges | $191.7183 | +$3.8623 | 2026-12-16T22:03:39.912686+00:00 |
| Pending reservations | $0.7129 | -$1.6575 | 2026-12-16T22:03:39.912686+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34703,
      "partial": 34,
      "pending": 103,
      "blocked": 144,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 16,
      "partial_with_blocked_tables": 21
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101580,
      "non_data_references": 18623,
      "blocked": 175,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 416,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.2,
    "as_of": "2026-12-16T21:59:08.677965+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129104298349,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93550,
    "failed_tables": 397,
    "held_tables": 33,
    "known_batch_tables": 102153,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9415464607,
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
  "worker_checkpoint_utc": "2026-12-16T21:59:06.319491+00:00",
  "spending": {
    "run_usd": 133.1877778,
    "project_usd": 191.7182558,
    "project_pending_reservations_usd": 0.71286
  }
}
```
