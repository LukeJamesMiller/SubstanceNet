# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T00:22:19.624091+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T00:19:15.504359+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 3 returned; supervisor: working.

**Activity:** Reconcile pool receipt, then stage split-volume pilot if headroom constrained.

**Issue:** ValueError: substancenet_master_parallel.py: deterministic engine changed; review this compatibility edit:             active_disk_reservation = sum(entry["chunk"]["disk_bytes"] for entry in active) + sum(sh

**Budget:** $46.41 / $100 run; $104.94 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T00:17:18.799475+00:00 (300.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | +0 | 2026-12-16T00:19:15.504359+00:00 |
| Pending source files | 118 | +0 | 2026-12-16T00:19:15.504359+00:00 |
| Partial source files | 101 | +0 | 2026-12-16T00:19:15.504359+00:00 |
| Blocked source files | 212 | +0 | 2026-12-16T00:19:15.504359+00:00 |
| File coverage | 98.77% | +0.0000 pp | 2026-12-16T00:19:15.504359+00:00 |
| Validated batch tables | 100,492 | +24 | 2026-12-16T00:19:13.734455+00:00 |
| Output records | 9,073,219,403 | +6,180,386 | 2026-12-16T00:19:13.734455+00:00 |
| Accounted Parquet bytes | 94.04 GiB | +0.16 GiB | 2026-12-16T00:19:13.734455+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T00:19:13.734455+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T00:19:13.734455+00:00 |
| Active conversion workers | 0 | -1 | 2026-12-16T00:22:19.624186+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T00:22:19.652131+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T00:22:19.652131+00:00 |
| Primary free space | 52.93 GiB | -0.79 GiB | 2026-12-16T00:22:19.624091+00:00 |
| Data-volume free space | 0.62 GiB | -0.19 GiB | 2026-12-16T00:22:19.624091+00:00 |
| Run charges | $46.4113 | +$0.2916 | 2026-12-16T00:22:19.632441+00:00 |
| Project charges | $104.9417 | +$0.2916 | 2026-12-16T00:22:19.632441+00:00 |
| Pending reservations | $0.3774 | +$0.3774 | 2026-12-16T00:22:19.632441+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34565,
      "partial": 101,
      "pending": 118,
      "blocked": 212,
      "total": 34996,
      "non_data_references": 31609,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 30
    },
    "tables": null,
    "completed_percent": 98.77,
    "as_of": "2026-12-16T00:19:15.504359+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 100979664632,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92319,
    "failed_tables": 500,
    "held_tables": 41,
    "known_batch_tables": 101033,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9073219403,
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
  "worker_checkpoint_utc": "2026-12-16T00:19:13.734455+00:00",
  "spending": {
    "run_usd": 46.4112659,
    "project_usd": 104.9417439,
    "project_pending_reservations_usd": 0.377375
  }
}
```
