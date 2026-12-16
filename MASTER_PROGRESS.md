# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:40:10.651205+00:00

**File processing:** ~98.99% (34643/34996); measured 2026-12-16T04:37:55.280505+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working; 7 retained legacy reports awaiting review.

**Activity:** Review ACS return, then admit exact canonical work when the reader is proved; continue matching remaining legacy reports to current worklist.

**Issue:** None reported

**Budget:** $55.83 / $100 run; $114.36 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 3, 'open': 54}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:35:10.544355+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T04:37:55.280505+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T04:37:55.280505+00:00 |
| Partial source files | 26 | +0 | 2026-12-16T04:37:55.280505+00:00 |
| Blocked source files | 210 | +0 | 2026-12-16T04:37:55.280505+00:00 |
| File coverage | 98.99% | +0.0000 pp | 2026-12-16T04:37:55.280505+00:00 |
| Validated batch tables | 101,042 | +0 | 2026-12-16T04:37:52.967375+00:00 |
| Output records | 9,250,369,330 | +0 | 2026-12-16T04:37:52.967375+00:00 |
| Accounted Parquet bytes | 99.79 GiB | +0.00 GiB | 2026-12-16T04:37:52.967375+00:00 |
| Failed batch tables | 499 | +0 | 2026-12-16T04:37:52.967375+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T04:37:52.967375+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T04:40:10.651322+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T04:40:10.823180+00:00 |
| Returned repairs | 7 | -7 | 2026-12-16T04:40:10.823180+00:00 |
| Primary free space | 41.88 GiB | -0.42 GiB | 2026-12-16T04:40:10.651205+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T04:40:10.651205+00:00 |
| Run charges | $55.8266 | +$1.4828 | 2026-12-16T04:40:10.662257+00:00 |
| Project charges | $114.3570 | +$1.4828 | 2026-12-16T04:40:10.662257+00:00 |
| Pending reservations | $0.4349 | +$0.4349 | 2026-12-16T04:40:10.662257+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34643,
      "partial": 26,
      "pending": 117,
      "blocked": 210,
      "total": 34996,
      "non_data_references": 31609,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 26
    },
    "tables": null,
    "completed_percent": 98.99,
    "as_of": "2026-12-16T04:37:55.280505+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107146222526,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92869,
    "failed_tables": 499,
    "held_tables": 33,
    "known_batch_tables": 101574,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9250369330,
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
  "worker_checkpoint_utc": "2026-12-16T04:37:52.967375+00:00",
  "spending": {
    "run_usd": 55.8265571,
    "project_usd": 114.3570351,
    "project_pending_reservations_usd": 0.43491
  }
}
```
