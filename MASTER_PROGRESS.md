# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T07:35:10.729896+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T07:33:03.559169+00:00.

**Workers:** 8 active / 8 requested. Engineering: 1 active, 1 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **23 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 1 repair.

**Fixes since previous report:** 2 integrated, 2 validated.

**Repair policy:** read directions revision c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448 at 2026-12-16T07:27:36.186207+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $75.57 / $100 run; $134.10 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 45, 'open': 565}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T07:30:10.831966+00:00 (299.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T07:33:03.559169+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T07:33:03.559169+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T07:33:03.559169+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T07:33:03.559169+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T07:33:03.559169+00:00 |
| Validated batch tables | 101,080 | +20 | 2026-12-16T07:35:10.553048+00:00 |
| Output records | 9,261,189,840 | +5,694,420 | 2026-12-16T07:35:10.553048+00:00 |
| Accounted Parquet bytes | 100.29 GiB | +0.33 GiB | 2026-12-16T07:35:10.553048+00:00 |
| Failed batch tables | 1,003 | -28 | 2026-12-16T07:35:10.553048+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T07:35:10.553048+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T07:35:10.553048+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T07:35:11.015279+00:00 |
| Returned repairs | 4 | -1 | 2026-12-16T07:35:11.015279+00:00 |
| Primary free space | 30.36 GiB | -1.14 GiB | 2026-12-16T07:35:10.729896+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T07:35:10.729896+00:00 |
| Run charges | $75.5735 | +$2.2496 | 2026-12-16T07:35:10.754177+00:00 |
| Project charges | $134.1040 | +$2.2496 | 2026-12-16T07:35:10.754177+00:00 |
| Pending reservations | $2.0597 | +$2.0597 | 2026-12-16T07:35:10.754177+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34643,
      "partial": 28,
      "pending": 115,
      "blocked": 198,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 28
    },
    "tables": null,
    "completed_percent": 99.03,
    "as_of": "2026-12-16T07:33:03.559169+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107683392706,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92907,
    "failed_tables": 1003,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9261189840,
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
    "disk_free_bytes": 2250252288,
    "available_bytes": 6811635712
  },
  "worker_checkpoint_utc": "2026-12-16T07:35:10.553048+00:00",
  "spending": {
    "run_usd": 75.573477,
    "project_usd": 134.103955,
    "project_pending_reservations_usd": 2.05968
  }
}
```
