# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T00:07:18.212634+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T00:02:23.349194+00:00.

**Workers:** 8 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** ValueError: substancenet_master_parallel.py: deterministic engine changed; review this compatibility edit:             active_disk_reservation = sum(entry["chunk"]["disk_bytes"] for entry in active) + sum(sh

**Budget:** $45.96 / $100 run; $104.49 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T00:02:17.157440+00:00 (301.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | +113 | 2026-12-16T00:02:23.349194+00:00 |
| Pending source files | 118 | +0 | 2026-12-16T00:02:23.349194+00:00 |
| Partial source files | 101 | -113 | 2026-12-16T00:02:23.349194+00:00 |
| Blocked source files | 212 | -14 | 2026-12-16T00:02:23.349194+00:00 |
| File coverage | 98.77% | baseline | 2026-12-16T00:02:23.349194+00:00 |
| Validated batch tables | 100,162 | +189 | 2026-12-16T00:07:17.311896+00:00 |
| Output records | 8,957,709,561 | +54,530,771 | 2026-12-16T00:07:17.311896+00:00 |
| Accounted Parquet bytes | 88.78 GiB | +2.26 GiB | 2026-12-16T00:07:17.311896+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T00:07:17.311896+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T00:07:17.311896+00:00 |
| Active conversion workers | 8 | +0 | 2026-12-16T00:07:17.311896+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T00:07:18.308448+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T00:07:18.308448+00:00 |
| Primary free space | 53.73 GiB | -0.02 GiB | 2026-12-16T00:07:18.212634+00:00 |
| Data-volume free space | 5.85 GiB | -2.44 GiB | 2026-12-16T00:07:18.212634+00:00 |
| Run charges | $45.9610 | +$0.0091 | 2026-12-16T00:07:18.249643+00:00 |
| Project charges | $104.4914 | +$0.0091 | 2026-12-16T00:07:18.249643+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T00:07:18.249643+00:00 |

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
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 99810,
      "non_data_references": 18523,
      "blocked": 353,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 2108,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 98.77,
    "as_of": "2026-12-16T00:02:23.349194+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 95328064159,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 91989,
    "failed_tables": 500,
    "held_tables": 41,
    "known_batch_tables": 100711,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 8957709561,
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
    "disk_free_bytes": 6291234816,
    "available_bytes": 6066118656
  },
  "worker_checkpoint_utc": "2026-12-16T00:07:17.311896+00:00",
  "spending": {
    "run_usd": 45.9609514,
    "project_usd": 104.4914294,
    "project_pending_reservations_usd": 0
  }
}
```
