# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T17:48:32.886473+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T09:01:51.459336+00:00.

**Workers:** 8 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T17:43:50.125618+00:00) · running · 64 selected IDs

**Repair mode:** Solve blockers; **5 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 3 repair.

**Fixes since previous report:** 0 integrated, 1 validated.

**Repair policy:** read directions revision 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc at 2026-12-16T17:43:33.523851+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $94.03 / $100 run; $152.56 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 378, 'open': 237}; queued conversions: 3.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T17:43:32.970172+00:00 (299.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Validated batch tables | 101,412 | +29 | 2026-12-16T17:48:32.051661+00:00 |
| Output records | 9,355,773,924 | +8,273,033 | 2026-12-16T17:48:32.051661+00:00 |
| Accounted Parquet bytes | 113.34 GiB | +0.99 GiB | 2026-12-16T17:48:32.051661+00:00 |
| Failed batch tables | 664 | -37 | 2026-12-16T17:48:32.051661+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T17:48:32.051661+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T17:48:32.051661+00:00 |
| Active repair agents | 3 | +3 | 2026-12-16T17:48:33.568544+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T17:48:33.568544+00:00 |
| Primary free space | 5.20 GiB | -1.28 GiB | 2026-12-16T17:48:32.886473+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T17:48:32.886473+00:00 |
| Run charges | $94.0297 | +$2.2959 | 2026-12-16T17:48:32.945538+00:00 |
| Project charges | $152.5601 | +$2.2959 | 2026-12-16T17:48:32.945538+00:00 |
| Pending reservations | $1.8478 | +$1.5187 | 2026-12-16T17:48:32.945538+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 198,
      "catalog_asset_ids": 66605,
      "completed": 34644,
      "missing_reader_or_table_mapping": 25,
      "non_data_references": 31621,
      "partial": 27,
      "partial_with_blocked_tables": 27,
      "pending": 115,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 516,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 9,
      "non_data_references": 18623,
      "pending": 435,
      "with_output_evidence": 101220,
      "without_matching_asset": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T09:01:51.459336+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 121695737967,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93239,
    "failed_tables": 664,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9355773924,
    "reused_parquet_tables": 8173,
    "running_tables": 8,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 2243899392,
    "available_bytes": 6329024512
  },
  "worker_checkpoint_utc": "2026-12-16T17:48:32.051661+00:00",
  "spending": {
    "run_usd": 94.0296637,
    "project_usd": 152.5601417,
    "project_pending_reservations_usd": 1.84779
  }
}
```
