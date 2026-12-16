# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T07:42:12.132720+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T07:36:59.971703+00:00.

**Workers:** 8 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **20 pending fixes** (switch at 15, resume at 5). Active workers: 8 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 2 validated.

**Repair policy:** read directions revision c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448 at 2026-12-16T07:27:36.186207+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $77.72 / $100 run; $136.25 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 114, 'open': 497}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T07:37:12.039369+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | not refreshed | 2026-12-16T07:36:59.971703+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T07:36:59.971703+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T07:36:59.971703+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T07:36:59.971703+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T07:36:59.971703+00:00 |
| Validated batch tables | 101,148 | +52 | 2026-12-16T07:42:12.094190+00:00 |
| Output records | 9,280,550,868 | +14,805,492 | 2026-12-16T07:42:12.094190+00:00 |
| Accounted Parquet bytes | 103.04 GiB | +2.03 GiB | 2026-12-16T07:42:12.094190+00:00 |
| Failed batch tables | 935 | -60 | 2026-12-16T07:42:12.094190+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T07:42:12.094190+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-16T07:42:12.094190+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T07:42:12.500005+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T07:42:12.500005+00:00 |
| Primary free space | 27.44 GiB | -2.19 GiB | 2026-12-16T07:42:12.132720+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T07:42:12.132720+00:00 |
| Run charges | $77.7162 | +$1.5827 | 2026-12-16T07:42:12.168614+00:00 |
| Project charges | $136.2467 | +$1.5827 | 2026-12-16T07:42:12.168614+00:00 |
| Pending reservations | $0.4337 | +$0.4337 | 2026-12-16T07:42:12.168614+00:00 |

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
    "as_of": "2026-12-16T07:36:59.971703+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 110641432240,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92975,
    "failed_tables": 935,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9280550868,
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
    "disk_free_bytes": 2246340608,
    "available_bytes": 6405128192
  },
  "worker_checkpoint_utc": "2026-12-16T07:42:12.094190+00:00",
  "spending": {
    "run_usd": 77.7162257,
    "project_usd": 136.2467037,
    "project_pending_reservations_usd": 0.43369
  }
}
```
