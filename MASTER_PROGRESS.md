# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-18T20:58:32.815612+00:00

**File processing:** ~99.88% (34942/34984); measured 2026-12-18T20:36:00.979115+00:00.

**Workers:** 0 active / 2 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-18T20:58:28.675866+00:00) · running · 2 selected IDs

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Importing retained conversion receipts.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Importing retained conversion receipts

**Issue:** Importing retained conversion receipts

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 624, 'open': 28}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T20:36:04.546133+00:00 (1348.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,942 | not refreshed | 2026-12-18T20:36:00.979115+00:00 |
| Pending source files | 26 | not refreshed | 2026-12-18T20:36:00.979115+00:00 |
| Partial source files | 4 | not refreshed | 2026-12-18T20:36:00.979115+00:00 |
| Blocked source files | 12 | not refreshed | 2026-12-18T20:36:00.979115+00:00 |
| File coverage | 99.88% | not refreshed | 2026-12-18T20:36:00.979115+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-18T20:58:28.905516+00:00 |
| Active repair agents | 0 | +0 | 2026-12-18T20:58:32.971671+00:00 |
| Returned repairs | 0 | +0 | 2026-12-18T20:58:32.971671+00:00 |
| Primary free space | 13.59 GiB | +12.91 GiB | 2026-12-18T20:58:32.815612+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-18T20:58:32.815612+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-18T20:58:32.836285+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-18T20:58:32.836285+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-18T20:58:32.836285+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 12,
      "catalog_asset_ids": 66605,
      "completed": 34942,
      "missing_reader_or_table_mapping": 12,
      "non_data_references": 31621,
      "partial": 4,
      "partial_with_blocked_tables": 2,
      "pending": 26,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 11,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18655,
      "pending": 121,
      "with_output_evidence": 102007,
      "without_matching_asset": 0
    },
    "completed_percent": 99.88,
    "as_of": "2026-12-18T20:36:00.979115+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "concrete_conversion_exceptions": 0,
    "reader_work_remaining": null,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": 8,
    "requested_workers": 2,
    "throttling_reason": "Importing retained conversion receipts",
    "resource_deferred": null,
    "disk_free_bytes": 2243170304,
    "available_bytes": 7659884544
  },
  "worker_checkpoint_utc": "2026-12-18T20:58:28.905516+00:00",
  "spending": {
    "run_usd": 205.8233808,
    "project_usd": 264.3538588,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
