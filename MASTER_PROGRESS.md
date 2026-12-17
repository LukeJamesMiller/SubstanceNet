# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-17T01:35:58.552517+00:00

**File processing:** ~99.75% (34897/34984); measured 2026-12-17T01:34:17.849221+00:00.

**Workers:** 1 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: waiting_for_work (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T01:35:06.539523+00:00) · running · 4 selected IDs

**Repair mode:** Solve blockers; **7 pending fixes** (switch at 15, resume at 5). Active workers: 1 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $198.47 / $210 run; $257.00 / $270 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 612, 'open': 14}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T01:30:58.268138+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,897 | +0 | 2026-12-17T01:34:17.849221+00:00 |
| Pending source files | 72 | -1 | 2026-12-17T01:34:17.849221+00:00 |
| Partial source files | 3 | +1 | 2026-12-17T01:34:17.849221+00:00 |
| Blocked source files | 12 | +0 | 2026-12-17T01:34:17.849221+00:00 |
| File coverage | 99.75% | +0.0000 pp | 2026-12-17T01:34:17.849221+00:00 |
| Validated batch tables | 101,923 | +4 | 2026-12-17T01:35:58.247142+00:00 |
| Output records | 9,439,754,864 | +1,138,848 | 2026-12-17T01:35:58.247142+00:00 |
| Accounted Parquet bytes | 120.65 GiB | +0.12 GiB | 2026-12-17T01:35:58.247142+00:00 |
| Failed batch tables | 248 | +0 | 2026-12-17T01:35:58.247142+00:00 |
| Held batch tables | 20 | +0 | 2026-12-17T01:35:58.247142+00:00 |
| Active conversion workers | 1 | +1 | 2026-12-17T01:35:58.247142+00:00 |
| Active repair agents | 0 | +0 | 2026-12-17T01:35:58.786493+00:00 |
| Returned repairs | 0 | +0 | 2026-12-17T01:35:58.786493+00:00 |
| Primary free space | 9.23 GiB | -0.21 GiB | 2026-12-17T01:35:58.552517+00:00 |
| Data-volume free space | 2.09 GiB | -0.11 GiB | 2026-12-17T01:35:58.552517+00:00 |
| Run charges | $198.4725 | +$1.9784 | 2026-12-17T01:35:58.574061+00:00 |
| Project charges | $257.0029 | +$1.9784 | 2026-12-17T01:35:58.574061+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-17T01:35:58.574061+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34897,
      "partial": 3,
      "pending": 72,
      "blocked": 12,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 1
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101777,
      "non_data_references": 18655,
      "blocked": 9,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 353,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.75,
    "as_of": "2026-12-17T01:34:17.849221+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 129551595913,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93750,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102192,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9439754864,
    "reused_parquet_tables": 8173,
    "running_tables": 1,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 1,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": null,
    "resource_deferred": 0,
    "disk_free_bytes": 2248654848,
    "available_bytes": 6060220416
  },
  "worker_checkpoint_utc": "2026-12-17T01:35:58.247142+00:00",
  "spending": {
    "run_usd": 198.4724628,
    "project_usd": 257.0029408,
    "project_pending_reservations_usd": 0.329125
  }
}
```
