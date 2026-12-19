# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-19T00:01:59.988810+00:00

**File processing:** ~99.96% (34963/34976); measured 2026-12-18T23:57:06.105328+00:00.

**Workers:** 1 active / 1 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-18T23:56:59.424206+00:00) · running · 1 selected IDs

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 1 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 632, 'open': 20}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T23:57:03.941728+00:00 (296.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,963 | +8 | 2026-12-18T23:57:06.105328+00:00 |
| Pending source files | 5 | -8 | 2026-12-18T23:57:06.105328+00:00 |
| Partial source files | 3 | +0 | 2026-12-18T23:57:06.105328+00:00 |
| Blocked source files | 5 | -1 | 2026-12-18T23:57:06.105328+00:00 |
| File coverage | 99.96% | baseline | 2026-12-18T23:57:06.105328+00:00 |
| Validated batch tables | 102,256 | +0 | 2026-12-19T00:01:59.067605+00:00 |
| Output records | 10,027,342,343 | +0 | 2026-12-19T00:01:59.067605+00:00 |
| Accounted Parquet bytes | 144.99 GiB | +0.00 GiB | 2026-12-19T00:01:59.067605+00:00 |
| Failed batch tables | 248 | +0 | 2026-12-19T00:01:59.067605+00:00 |
| Held batch tables | 20 | +0 | 2026-12-19T00:01:59.067605+00:00 |
| Active conversion workers | 1 | +0 | 2026-12-19T00:01:59.067605+00:00 |
| Active repair agents | 0 | +0 | 2026-12-19T00:02:00.161166+00:00 |
| Returned repairs | 0 | +0 | 2026-12-19T00:02:00.161166+00:00 |
| Primary free space | 3.07 GiB | -0.49 GiB | 2026-12-19T00:01:59.988810+00:00 |
| Data-volume free space | 0.83 GiB | +0.00 GiB | 2026-12-19T00:01:59.988810+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-19T00:02:00.010479+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-19T00:02:00.010479+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-19T00:02:00.010479+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 5,
      "catalog_asset_ids": 66605,
      "completed": 34963,
      "missing_reader_or_table_mapping": 5,
      "non_data_references": 31629,
      "partial": 3,
      "partial_with_blocked_tables": 1,
      "pending": 5,
      "total": 34976,
      "without_table_entries": 0
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 8,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 37,
      "non_data_references": 18658,
      "pending": 7,
      "with_output_evidence": 102121,
      "without_matching_asset": 0
    },
    "completed_percent": 99.96,
    "as_of": "2026-12-18T23:57:06.105328+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 155686962183,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 94083,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102525,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 10027342343,
    "reused_parquet_tables": 8173,
    "running_tables": 1,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 1,
    "configured_workers": 8,
    "requested_workers": 1,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 891977728,
    "available_bytes": 7041302528
  },
  "worker_checkpoint_utc": "2026-12-19T00:01:59.067605+00:00",
  "spending": {
    "run_usd": 205.8233808,
    "project_usd": 264.3538588,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
