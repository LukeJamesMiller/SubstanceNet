# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T00:17:18.799475+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T00:12:22.334753+00:00.

**Workers:** 1 active / 8 requested. Engineering: 0 active, 3 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** ValueError: substancenet_master_parallel.py: deterministic engine changed; review this compatibility edit:             active_disk_reservation = sum(entry["chunk"]["disk_bytes"] for entry in active) + sum(sh

**Budget:** $46.12 / $100 run; $104.65 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T00:12:18.306233+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | +0 | 2026-12-16T00:12:22.334753+00:00 |
| Pending source files | 118 | +0 | 2026-12-16T00:12:22.334753+00:00 |
| Partial source files | 101 | +0 | 2026-12-16T00:12:22.334753+00:00 |
| Blocked source files | 212 | +0 | 2026-12-16T00:12:22.334753+00:00 |
| File coverage | 98.77% | +0.0000 pp | 2026-12-16T00:12:22.334753+00:00 |
| Validated batch tables | 100,468 | +167 | 2026-12-16T00:17:17.929332+00:00 |
| Output records | 9,067,039,017 | +62,342,001 | 2026-12-16T00:17:17.929332+00:00 |
| Accounted Parquet bytes | 93.88 GiB | +2.56 GiB | 2026-12-16T00:17:17.929332+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T00:17:17.929332+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T00:17:17.929332+00:00 |
| Active conversion workers | 1 | -7 | 2026-12-16T00:17:17.929332+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T00:17:18.828703+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T00:17:18.828703+00:00 |
| Primary free space | 53.72 GiB | -0.00 GiB | 2026-12-16T00:17:18.799475+00:00 |
| Data-volume free space | 0.82 GiB | -2.55 GiB | 2026-12-16T00:17:18.799475+00:00 |
| Run charges | $46.1197 | +$0.0000 | 2026-12-16T00:17:18.807857+00:00 |
| Project charges | $104.6502 | +$0.0000 | 2026-12-16T00:17:18.807857+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T00:17:18.807857+00:00 |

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
      "with_output_evidence": 100138,
      "non_data_references": 18523,
      "blocked": 353,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 1780,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 98.77,
    "as_of": "2026-12-16T00:12:22.334753+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 100805776266,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 92295,
    "failed_tables": 500,
    "held_tables": 41,
    "known_batch_tables": 101010,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9067039017,
    "reused_parquet_tables": 8173,
    "running_tables": 1,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 1,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Resource admission: memory headroom 5725917184 bytes, next minimum 265998336; disk headroom 961700 bytes, next minimum 134217728; alternate cache headroom 57142657024 bytes",
    "resource_deferred": 0,
    "disk_free_bytes": 881541120,
    "available_bytes": 6516797440
  },
  "worker_checkpoint_utc": "2026-12-16T00:17:17.929332+00:00",
  "spending": {
    "run_usd": 46.1197032,
    "project_usd": 104.6501812,
    "project_pending_reservations_usd": 0
  }
}
```
