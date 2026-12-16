# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T05:20:15.073670+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:18:36.506473+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working; 6 retained legacy reports awaiting review.

**Activity:** Recovering completed receipts: row-36-gzip

**Issue:** Recovering completed receipts: row-36-gzip

**Budget:** $64.95 / $100 run; $123.49 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 17, 'open': 589}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:15:14.398060+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T05:18:36.506473+00:00 |
| Validated batch tables | 101,057 | +2 | 2026-12-16T05:20:14.463843+00:00 |
| Output records | 9,254,641,257 | +569,442 | 2026-12-16T05:20:14.463843+00:00 |
| Accounted Parquet bytes | 99.95 GiB | +0.01 GiB | 2026-12-16T05:20:14.463843+00:00 |
| Failed batch tables | 1,034 | -2 | 2026-12-16T05:20:14.463843+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T05:20:14.463843+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T05:20:14.463843+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T05:20:15.222596+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T05:20:15.222596+00:00 |
| Primary free space | 9.16 GiB | -0.02 GiB | 2026-12-16T05:20:15.073670+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T05:20:15.073670+00:00 |
| Run charges | $64.9549 | +$1.1132 | 2026-12-16T05:20:15.085135+00:00 |
| Project charges | $123.4853 | +$1.1132 | 2026-12-16T05:20:15.085135+00:00 |
| Pending reservations | $0.4648 | -$0.0217 | 2026-12-16T05:20:15.085135+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 198,
      "catalog_asset_ids": 66605,
      "completed": 34643,
      "missing_reader_or_table_mapping": 25,
      "non_data_references": 31621,
      "partial": 28,
      "partial_with_blocked_tables": 28,
      "pending": 115,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 849,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 9,
      "non_data_references": 18623,
      "pending": 428,
      "with_output_evidence": 100894,
      "without_matching_asset": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T05:18:36.506473+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107317249483,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92884,
    "failed_tables": 1034,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9254641257,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Recovering completed receipts: row-36-gzip",
    "resource_deferred": null,
    "disk_free_bytes": 2251014144,
    "available_bytes": 7319597056
  },
  "worker_checkpoint_utc": "2026-12-16T05:20:14.463843+00:00",
  "spending": {
    "run_usd": 64.9548514,
    "project_usd": 123.4853294,
    "project_pending_reservations_usd": 0.464835
  }
}
```
