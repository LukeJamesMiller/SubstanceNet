# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-18T20:04:25.890134+00:00

**File processing:** ~99.88% (34942/34984); measured 2026-12-18T19:59:28.680417+00:00.

**Workers:** 5 active / 8 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-18T19:54:22.627428+00:00) · running · dispatcher selection 

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 5 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Resource admission: memory headroom 1474297856 bytes, next minimum 319098880; output headroom 364556516 bytes, next minimum 390420334; cache headroom 364556516 bytes, next minimum 0; journal filesystem headroom 1679347712 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Converting and spot-checking for row-47-acs-2016-flat-sequence | 76/196 validated | 26 pilots, 16 spot checks, 0 mismatches this run

**Issue:** Resource admission: memory headroom 1474297856 bytes, next minimum 319098880; output headroom 364556516 bytes, next minimum 390420334; cache headroom 364556516 bytes, next minimum 0; journal filesystem headroom 1679347712 bytes

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 624, 'open': 28}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T19:59:22.865494+00:00 (303.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,942 | +45 | 2026-12-18T19:59:28.680417+00:00 |
| Pending source files | 26 | -46 | 2026-12-18T19:59:28.680417+00:00 |
| Partial source files | 4 | +1 | 2026-12-18T19:59:28.680417+00:00 |
| Blocked source files | 12 | +0 | 2026-12-18T19:59:28.680417+00:00 |
| File coverage | 99.88% | +0.1286 pp | 2026-12-18T19:59:28.680417+00:00 |
| Validated batch tables | 102,111 | +39 | 2026-12-18T20:04:25.391211+00:00 |
| Output records | 9,479,098,092 | +11,103,768 | 2026-12-18T20:04:25.391211+00:00 |
| Accounted Parquet bytes | 126.63 GiB | +2.69 GiB | 2026-12-18T20:04:25.391211+00:00 |
| Failed batch tables | 250 | +0 | 2026-12-18T20:04:25.391211+00:00 |
| Held batch tables | 20 | +0 | 2026-12-18T20:04:25.391211+00:00 |
| Active conversion workers | 5 | -3 | 2026-12-18T20:04:25.391211+00:00 |
| Active repair agents | 0 | +0 | 2026-12-18T20:04:26.250115+00:00 |
| Returned repairs | 0 | +0 | 2026-12-18T20:04:26.250115+00:00 |
| Primary free space | 2.60 GiB | -2.58 GiB | 2026-12-18T20:04:25.890134+00:00 |
| Data-volume free space | 2.06 GiB | -0.00 GiB | 2026-12-18T20:04:25.890134+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-18T20:04:25.936776+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-18T20:04:25.936776+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-18T20:04:25.936776+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34942,
      "partial": 4,
      "pending": 26,
      "blocked": 12,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 12,
      "partial_with_blocked_tables": 2
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101930,
      "non_data_references": 18655,
      "blocked": 11,
      "adopted_outputs": 115,
      "direct_output_links": 29,
      "pending": 198,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.88,
    "as_of": "2026-12-18T19:59:28.680417+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 135965068582,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93938,
    "failed_tables": 250,
    "held_tables": 20,
    "known_batch_tables": 102386,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9479098092,
    "reused_parquet_tables": 8173,
    "running_tables": 5,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 5,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Resource admission: memory headroom 1474297856 bytes, next minimum 319098880; output headroom 364556516 bytes, next minimum 390420334; cache headroom 364556516 bytes, next minimum 0; journal filesystem headroom 1679347712 bytes",
    "resource_deferred": 0,
    "disk_free_bytes": 2216218624,
    "available_bytes": 3643711488
  },
  "worker_checkpoint_utc": "2026-12-18T20:04:25.391211+00:00",
  "spending": {
    "run_usd": 205.8233808,
    "project_usd": 264.3538588,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
