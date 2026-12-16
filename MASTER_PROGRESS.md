# SubstanceNet master progress

## Parquet master

**State:** reloading | **Observed UTC:** 2026-12-16T08:51:59.453521+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T08:32:17.181935+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: reloading (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **10 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 1 integrated, 0 validated.

**Repair policy:** read directions revision 0b29e05cdc2372648e1fdf750f8de33c53fc640ba103348a5be4996f329338fd at 2026-12-16T08:44:28.698690+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible; Controller activation requested: Activate tested exact historical-scope adjudication at idle boundary. Preview 48 LEHD namespaces, 104 documentary references and mixed HUD cohort together; DDL separately. Verify before committing ledger changes..

**Controller:** next-04.2-native-recovery; owner direction read: 0b29e05cdc2372648e1fdf750f8de33c53fc640ba103348a5be4996f329338fd.

**Activity:** Prioritize original scopes for outstanding fixes and verify safe storage recovery before modifying historical generations.

**Issue:** Controller activation requested: Activate tested exact historical-scope adjudication at idle boundary. Preview 48 LEHD namespaces, 104 documentary references and mixed HUD cohort together; DDL separately. Verify before committing ledger changes.

**Budget:** $87.15 / $100 run; $145.68 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 279, 'open': 333}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T08:49:42.772177+00:00 (136.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Validated batch tables | 101,310 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Output records | 9,326,675,670 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Accounted Parquet bytes | 109.89 GiB | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Failed batch tables | 781 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T08:51:59.453677+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T08:51:59.614669+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T08:51:59.614669+00:00 |
| Primary free space | 21.95 GiB | -0.00 GiB | 2026-12-16T08:51:59.453521+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-16T08:51:59.453521+00:00 |
| Run charges | $87.1521 | +$0.5087 | 2026-12-16T08:51:59.465584+00:00 |
| Project charges | $145.6825 | +$0.5087 | 2026-12-16T08:51:59.465584+00:00 |
| Pending reservations | $0.3291 | -$0.4206 | 2026-12-16T08:51:59.465584+00:00 |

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
    "bytes_written": 117993767055,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93137,
    "failed_tables": 781,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9326675670,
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
  "worker_checkpoint_utc": "2026-12-16T08:32:14.147507+00:00",
  "spending": {
    "run_usd": 87.1520593,
    "project_usd": 145.6825373,
    "project_pending_reservations_usd": 0.329125
  }
}
```
