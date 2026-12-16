# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T05:05:13.465665+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:01:36.508367+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working; 6 retained legacy reports awaiting review.

**Activity:** Indexing retained validated output references

**Issue:** Indexing retained validated output references

**Budget:** $60.95 / $100 run; $119.48 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 9, 'open': 597}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:00:12.636685+00:00 (300.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T05:01:36.508367+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T05:01:36.508367+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T05:01:36.508367+00:00 |
| Blocked source files | 198 | -12 | 2026-12-16T05:01:36.508367+00:00 |
| File coverage | 99.03% | baseline | 2026-12-16T05:01:36.508367+00:00 |
| Validated batch tables | 101,049 | +2 | 2026-12-16T05:05:12.530821+00:00 |
| Output records | 9,252,363,489 | +569,442 | 2026-12-16T05:05:12.530821+00:00 |
| Accounted Parquet bytes | 99.92 GiB | +0.01 GiB | 2026-12-16T05:05:12.530821+00:00 |
| Failed batch tables | 1,042 | -1 | 2026-12-16T05:05:12.530821+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T05:05:12.530821+00:00 |
| Active conversion workers | 0 | -1 | 2026-12-16T05:05:12.530821+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T05:05:13.679330+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T05:05:13.679330+00:00 |
| Primary free space | 11.58 GiB | -1.59 GiB | 2026-12-16T05:05:13.465665+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T05:05:13.465665+00:00 |
| Run charges | $60.9541 | +$1.3532 | 2026-12-16T05:05:13.482461+00:00 |
| Project charges | $119.4845 | +$1.3532 | 2026-12-16T05:05:13.482461+00:00 |
| Pending reservations | $0.9337 | +$0.4128 | 2026-12-16T05:05:13.482461+00:00 |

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
      "blocked": 857,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 9,
      "non_data_references": 18623,
      "pending": 428,
      "with_output_evidence": 100886,
      "without_matching_asset": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T05:01:36.508367+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 107285310918,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92876,
    "failed_tables": 1042,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9252363489,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Indexing retained validated output references",
    "resource_deferred": null,
    "disk_free_bytes": 2251091968,
    "available_bytes": 7424266240
  },
  "worker_checkpoint_utc": "2026-12-16T05:05:12.530821+00:00",
  "spending": {
    "run_usd": 60.954050699999996,
    "project_usd": 119.4845287,
    "project_pending_reservations_usd": 0.9337
  }
}
```
