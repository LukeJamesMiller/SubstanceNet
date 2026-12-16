# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T21:53:39.546393+00:00

**File processing:** ~99.16% (34691/34984); measured 2026-12-16T21:43:44.804653+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T21:43:44.838951+00:00) · returned · 16 selected IDs · validated 16, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **11 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 3 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264 at 2026-12-16T21:43:56.840249+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264.

**Activity:** Review returned scopes before queueing conversions; keep distinct source-role counterexamples.

**Issue:** None reported

**Budget:** $126.82 / $180 run; $185.35 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 570, 'open': 50}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:48:39.027538+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,691 | not refreshed | 2026-12-16T21:43:44.804653+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T21:43:44.804653+00:00 |
| Partial source files | 22 | not refreshed | 2026-12-16T21:43:44.804653+00:00 |
| Blocked source files | 156 | not refreshed | 2026-12-16T21:43:44.804653+00:00 |
| File coverage | 99.16% | not refreshed | 2026-12-16T21:43:44.804653+00:00 |
| Validated batch tables | 101,699 | not refreshed | 2026-12-16T21:43:42.262597+00:00 |
| Output records | 9,407,336,191 | not refreshed | 2026-12-16T21:43:42.262597+00:00 |
| Accounted Parquet bytes | 120.03 GiB | not refreshed | 2026-12-16T21:43:42.262597+00:00 |
| Failed batch tables | 409 | not refreshed | 2026-12-16T21:43:42.262597+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T21:43:42.262597+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T21:53:39.546623+00:00 |
| Active repair agents | 3 | +0 | 2026-12-16T21:53:39.710773+00:00 |
| Returned repairs | 0 | +0 | 2026-12-16T21:53:39.710773+00:00 |
| Primary free space | 12.67 GiB | -0.06 GiB | 2026-12-16T21:53:39.546393+00:00 |
| Data-volume free space | 5.57 GiB | -0.00 GiB | 2026-12-16T21:53:39.546393+00:00 |
| Run charges | $126.8178 | +$2.7536 | 2026-12-16T21:53:39.562161+00:00 |
| Project charges | $185.3482 | +$2.7536 | 2026-12-16T21:53:39.562161+00:00 |
| Pending reservations | $1.7314 | +$0.6107 | 2026-12-16T21:53:39.562161+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34691,
      "partial": 22,
      "pending": 115,
      "blocked": 156,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 16,
      "partial_with_blocked_tables": 21
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101556,
      "non_data_references": 18623,
      "blocked": 187,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 428,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.16,
    "as_of": "2026-12-16T21:43:44.804653+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 128885962374,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93526,
    "failed_tables": 409,
    "held_tables": 33,
    "known_batch_tables": 102141,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9407336191,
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
  "worker_checkpoint_utc": "2026-12-16T21:43:42.262597+00:00",
  "spending": {
    "run_usd": 126.8177531,
    "project_usd": 185.3482311,
    "project_pending_reservations_usd": 1.7313649999999998
  }
}
```
