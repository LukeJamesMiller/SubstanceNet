# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T08:57:03.112439+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T08:32:17.181935+00:00.

**Workers:** 8 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: waiting_for_work (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **9 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 1 repair.

**Fixes since previous report:** 3 integrated, 1 validated.

**Repair policy:** read directions revision 56804ad11f79f8897257894f98d9b2a18ca60c5750cf58ad0aac73919e1f43ea at 2026-12-16T08:56:21.849253+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 56804ad11f79f8897257894f98d9b2a18ca60c5750cf58ad0aac73919e1f43ea.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $90.12 / $100 run; $148.65 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 317, 'open': 297}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T08:52:03.871931+00:00 (299.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Validated batch tables | 101,348 | +38 | 2026-12-16T08:57:02.745140+00:00 |
| Output records | 9,337,516,196 | +10,840,526 | 2026-12-16T08:57:02.745140+00:00 |
| Accounted Parquet bytes | 111.16 GiB | +1.27 GiB | 2026-12-16T08:57:02.745140+00:00 |
| Failed batch tables | 735 | -46 | 2026-12-16T08:57:02.745140+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T08:57:02.745140+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T08:57:02.745140+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T08:57:03.561609+00:00 |
| Returned repairs | 2 | -1 | 2026-12-16T08:57:03.561609+00:00 |
| Primary free space | 7.54 GiB | -14.41 GiB | 2026-12-16T08:57:03.112439+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T08:57:03.112439+00:00 |
| Run charges | $90.1151 | +$2.9630 | 2026-12-16T08:57:03.151934+00:00 |
| Project charges | $148.6456 | +$2.9630 | 2026-12-16T08:57:03.151934+00:00 |
| Pending reservations | $0.7404 | +$0.4113 | 2026-12-16T08:57:03.151934+00:00 |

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
    "tables": null,
    "completed_percent": 99.03,
    "as_of": "2026-12-16T08:32:17.181935+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 119357316586,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93175,
    "failed_tables": 735,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9337516196,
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
    "disk_free_bytes": 2243411968,
    "available_bytes": 6386929664
  },
  "worker_checkpoint_utc": "2026-12-16T08:57:02.745140+00:00",
  "spending": {
    "run_usd": 90.1150755,
    "project_usd": 148.6455535,
    "project_pending_reservations_usd": 0.7404
  }
}
```
