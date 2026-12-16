# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T03:28:50.646312+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T00:19:15.504359+00:00.

**Workers:** 0 active / 1 requested. Engineering: deterministic only; 22 retained legacy reports awaiting review.

**Activity:** Confirm the controller's supported reload path and reissue the exact CMS pilot once the patched overlay is loaded.

**Issue:** None reported

**Budget:** $48.01 / $100 run; $106.54 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'open': 54}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T03:15:07.422636+00:00 (823.2s; previous GitHub report)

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
| Active conversion workers | 0 | +0 | 2026-12-16T03:28:50.646467+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T03:28:50.754932+00:00 |
| Returned repairs | 22 | +22 | 2026-12-16T03:28:50.754932+00:00 |
| Primary free space | 52.92 GiB | -0.00 GiB | 2026-12-16T03:28:50.646312+00:00 |
| Data-volume free space | 0.62 GiB | -0.00 GiB | 2026-12-16T03:28:50.646312+00:00 |
| Run charges | $48.0073 | +$0.0000 | 2026-12-16T03:28:50.655697+00:00 |
| Project charges | $106.5377 | +$0.0000 | 2026-12-16T03:28:50.655697+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T03:28:50.655697+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 212,
      "catalog_asset_ids": 66605,
      "completed": 34565,
      "missing_reader_or_table_mapping": 25,
      "non_data_references": 31609,
      "partial": 101,
      "partial_with_blocked_tables": 30,
      "pending": 118,
      "total": 34996,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 353,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 9,
      "non_data_references": 18523,
      "pending": 1589,
      "with_output_evidence": 100329,
      "without_matching_asset": 0
    },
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
