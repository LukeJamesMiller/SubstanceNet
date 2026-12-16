# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T07:23:46.760820+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:59:34.687992+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 5 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **23 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 2 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 8a065d12401754dce985307fc5e220093ea5e53ddec660ea40f68880c4d65a50 at 2026-12-16T05:52:28.443329+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 8a065d12401754dce985307fc5e220093ea5e53ddec660ea40f68880c4d65a50.

**Activity:** Review actual row-59 artifacts and returned controller changes before activation; verify sibling admission and canonical outcomes.

**Issue:** None reported

**Budget:** $71.89 / $100 run; $130.42 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 20, 'open': 588}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T07:18:46.806494+00:00 (300.0s; previous GitHub report)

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
| Active conversion workers | 0 | +0 | 2026-12-16T07:23:46.760925+00:00 |
| Active repair agents | 2 | +2 | 2026-12-16T07:23:46.882000+00:00 |
| Returned repairs | 5 | -1 | 2026-12-16T07:23:46.882000+00:00 |
| Primary free space | 31.51 GiB | -0.01 GiB | 2026-12-16T07:23:46.760820+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T07:23:46.760820+00:00 |
| Run charges | $71.8920 | +$2.2938 | 2026-12-16T07:23:46.772838+00:00 |
| Project charges | $130.4225 | +$2.2938 | 2026-12-16T07:23:46.772838+00:00 |
| Pending reservations | $0.3338 | +$0.3338 | 2026-12-16T07:23:46.772838+00:00 |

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
    "run_usd": 71.8919788,
    "project_usd": 130.4224568,
    "project_pending_reservations_usd": 0.33381
  }
}
```
