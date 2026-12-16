# SubstanceNet master progress

## Parquet master

**State:** starting | **Observed UTC:** 2026-12-16T17:43:32.970172+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T09:01:51.459336+00:00.

**Workers:** 0 active / 8 requested. Engineering: deterministic only; 2 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **6 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc at 2026-12-16T17:43:33.523851+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.3-native-recovery; owner direction read: 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc.

**Activity:** starting

**Issue:** None reported

**Budget:** $91.73 / $100 run; $150.26 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 353, 'open': 261}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T09:01:51.889467+00:00 (31301.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T09:01:51.459336+00:00 |
| Validated batch tables | 101,383 | not refreshed | 2026-12-16T09:01:48.368743+00:00 |
| Output records | 9,347,500,891 | not refreshed | 2026-12-16T09:01:48.368743+00:00 |
| Accounted Parquet bytes | 112.34 GiB | not refreshed | 2026-12-16T09:01:48.368743+00:00 |
| Failed batch tables | 701 | not refreshed | 2026-12-16T09:01:48.368743+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T09:01:48.368743+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T17:43:32.970415+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T17:43:33.198441+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T17:43:33.198441+00:00 |
| Primary free space | 6.48 GiB | -0.02 GiB | 2026-12-16T17:43:32.970172+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-16T17:43:32.970172+00:00 |
| Run charges | $91.7338 | +$0.0000 | 2026-12-16T17:43:32.984091+00:00 |
| Project charges | $150.2643 | +$0.0000 | 2026-12-16T17:43:32.984091+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T17:43:32.984091+00:00 |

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
    "as_of": "2026-12-16T09:01:51.459336+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 120628262312,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93210,
    "failed_tables": 701,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9347500891,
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
  "worker_checkpoint_utc": "2026-12-16T09:01:48.368743+00:00",
  "spending": {
    "run_usd": 91.7338079,
    "project_usd": 150.2642859,
    "project_pending_reservations_usd": 0.329125
  }
}
```
