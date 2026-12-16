# SubstanceNet master progress

## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-16T03:15:07.422636+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T00:19:15.504359+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: blocked.

**Activity:** Confirm the controller's supported reload path and reissue the exact CMS pilot once the patched overlay is loaded.

**Issue:** Q-054 is still awaiting an orderly same-run controller restart. The retained launch receipt shows the old controller rejecting the installed split-storage edit before admission; the production volume has only 638 MiB free. No conversion or repair is active. Preserve the existing run and ledger, restart with the patched controller, and then retry the exact CMS pilot. The private checkpoint remains incomplete with 1,942 required locator gaps.

**Budget:** $48.01 / $100 run; $106.54 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T03:14:40.414066+00:00 (27.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Pending source files | 118 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Partial source files | 101 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Blocked source files | 212 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| File coverage | 98.77% | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Validated batch tables | 100,492 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Output records | 9,073,219,403 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Accounted Parquet bytes | 94.04 GiB | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Failed batch tables | 500 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Held batch tables | 41 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T03:15:07.422730+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T03:15:07.450376+00:00 |
| Returned repairs | 0 | +0 | 2026-12-16T03:15:07.450376+00:00 |
| Primary free space | 52.93 GiB | -0.00 GiB | 2026-12-16T03:15:07.422636+00:00 |
| Data-volume free space | 0.62 GiB | +0.00 GiB | 2026-12-16T03:15:07.422636+00:00 |
| Run charges | $48.0073 | +$0.0900 | 2026-12-16T03:15:07.430958+00:00 |
| Project charges | $106.5377 | +$0.0900 | 2026-12-16T03:15:07.430958+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T03:15:07.430958+00:00 |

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
    "run_usd": 48.0072612,
    "project_usd": 106.5377392,
    "project_pending_reservations_usd": 0
  }
}
```
