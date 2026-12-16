# SubstanceNet master progress

## Parquet master

**State:** reloading | **Observed UTC:** 2026-12-16T07:30:06.321683+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:59:34.687992+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 2 returned; supervisor: reloading (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 5 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **25 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448 at 2026-12-16T07:27:36.186207+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible; Controller activation requested: Activate combined tested reference-disposition validation and sibling retry admission on existing run. Next exercise 0092 estimate exact canonical scope and reconcile reference outcomes..

**Controller:** next-04.2-native-recovery; owner direction read: c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448.

**Activity:** Review actual row-59 artifacts and returned controller changes before activation; verify sibling admission and canonical outcomes.

**Issue:** Controller activation requested: Activate combined tested reference-disposition validation and sibling retry admission on existing run. Next exercise 0092 estimate exact canonical scope and reconcile reference outcomes.

**Budget:** $73.32 / $100 run; $131.85 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 20, 'open': 588}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T07:28:47.281050+00:00 (79.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Validated batch tables | 101,060 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Output records | 9,255,495,420 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Accounted Parquet bytes | 99.96 GiB | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Failed batch tables | 1,031 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T07:30:06.321799+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T07:30:06.454648+00:00 |
| Returned repairs | 7 | +1 | 2026-12-16T07:30:06.454648+00:00 |
| Primary free space | 31.50 GiB | -0.00 GiB | 2026-12-16T07:30:06.321683+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T07:30:06.321683+00:00 |
| Run charges | $73.3239 | +$0.3883 | 2026-12-16T07:30:06.333103+00:00 |
| Project charges | $131.8544 | +$0.3883 | 2026-12-16T07:30:06.333103+00:00 |
| Pending reservations | $0.0000 | -$0.4641 | 2026-12-16T07:30:06.333103+00:00 |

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
    "as_of": "2026-12-16T05:59:34.687992+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107331629760,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92887,
    "failed_tables": 1031,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9255495420,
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
  "worker_checkpoint_utc": "2026-12-16T05:59:32.857538+00:00",
  "spending": {
    "run_usd": 73.3238723,
    "project_usd": 131.8543503,
    "project_pending_reservations_usd": 0
  }
}
```
