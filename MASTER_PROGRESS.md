# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:27:13.648053+00:00

**File processing:** ~96.58% (33993/35196); measured 2026-12-15T23:22:11.502511+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 1 returned; supervisor: working.

**Activity:** Review returned work first; delegate IRS nested XLS repair when capacity allows.

**Issue:** None reported

**Budget:** $33.67 / $100 run; $92.20 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:22:13.447981+00:00 (300.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,993 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Pending source files | 128 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Partial source files | 631 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Blocked source files | 444 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| File coverage | 96.58% | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Validated batch tables | 98,832 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Output records | 8,832,995,210 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Accounted Parquet bytes | 83.70 GiB | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Failed batch tables | 534 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Held batch tables | 41 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:27:13.648167+00:00 |
| Active repair agents | 3 | +0 | 2026-12-15T23:27:13.666160+00:00 |
| Returned repairs | 1 | +1 | 2026-12-15T23:27:13.666160+00:00 |
| Primary free space | 65.83 GiB | -0.09 GiB | 2026-12-15T23:27:13.648053+00:00 |
| Data-volume free space | 6.47 GiB | -0.68 GiB | 2026-12-15T23:27:13.648053+00:00 |
| Run charges | $33.6702 | +$2.5055 | 2026-12-15T23:27:13.654479+00:00 |
| Project charges | $92.2006 | +$2.5055 | 2026-12-15T23:27:13.654479+00:00 |
| Pending reservations | $0.9297 | +$0.0631 | 2026-12-15T23:27:13.654479+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 33993,
      "partial": 631,
      "pending": 128,
      "blocked": 444,
      "total": 35196,
      "non_data_references": 31409,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 211,
      "partial_with_blocked_tables": 143
    },
    "tables": null,
    "completed_percent": 96.58,
    "as_of": "2026-12-15T23:22:11.502511+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 89874248457,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 90659,
    "failed_tables": 534,
    "held_tables": 41,
    "known_batch_tables": 99407,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8832995210,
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
  "worker_checkpoint_utc": "2026-12-15T23:22:08.161678+00:00",
  "spending": {
    "run_usd": 33.6701527,
    "project_usd": 92.2006307,
    "project_pending_reservations_usd": 0.929675
  }
}
```
