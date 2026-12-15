# SubstanceNet master progress

## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-15T22:12:03.030868+00:00

**File processing:** ~71.08% (25052/35245); measured 2026-12-15T22:07:07.182045+00:00.

**Workers:** 8 active / 8 requested. Engineering: 0 active, 0 returned.

**Activity:** Converting eligible retained census tables across source families

**Issue:** The private master is readable in a production sample, but the full deliverable is not verified. The coordinated conversion operation is active and the assembler explicitly refuses to refresh the source map while conversion writes are active. AtlasPlus retry completion is not established. Retain the existing map and reconcile the pool's next terminal receipt before refreshing and verifying the companion.

**Budget:** $16.87 / $100 run; $75.40 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:07:02.119681+00:00 (300.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 25,052 | +424 | 2026-12-15T22:07:07.182045+00:00 |
| Pending source files | 8,804 | -400 | 2026-12-15T22:07:07.182045+00:00 |
| Partial source files | 654 | +44 | 2026-12-15T22:07:07.182045+00:00 |
| Blocked source files | 735 | -68 | 2026-12-15T22:07:07.182045+00:00 |
| File coverage | 71.08% | +1.2030 pp | 2026-12-15T22:07:07.182045+00:00 |
| Validated batch tables | 86,356 | +468 | 2026-12-15T22:12:02.932330+00:00 |
| Output records | 6,729,192,747 | +181,647,656 | 2026-12-15T22:12:02.932330+00:00 |
| Accounted Parquet bytes | 68.28 GiB | +1.44 GiB | 2026-12-15T22:12:02.932330+00:00 |
| Failed batch tables | 901 | +79 | 2026-12-15T22:12:02.932330+00:00 |
| Held batch tables | 150 | -43 | 2026-12-15T22:12:02.932330+00:00 |
| Active conversion workers | 8 | +0 | 2026-12-15T22:12:02.932330+00:00 |
| Active repair agents | 0 | +0 | 2026-12-15T22:12:03.055206+00:00 |
| Returned repairs | 0 | +0 | 2026-12-15T22:12:03.055206+00:00 |
| Primary free space | 76.29 GiB | -1.38 GiB | 2026-12-15T22:12:03.030868+00:00 |
| Data-volume free space | 9.60 GiB | -1.17 GiB | 2026-12-15T22:12:03.030868+00:00 |
| Run charges | $16.8672 | +$0.0000 | 2026-12-15T22:12:03.053995+00:00 |
| Project charges | $75.3977 | +$0.0000 | 2026-12-15T22:12:03.053995+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-15T22:12:03.053995+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 25052,
      "partial": 654,
      "pending": 8804,
      "blocked": 735,
      "total": 35245,
      "non_data_references": 31360,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 243,
      "partial_with_blocked_tables": 165
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 85773,
      "non_data_references": 405,
      "blocked": 4523,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 30093,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 0,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 71.08,
    "as_of": "2026-12-15T22:07:07.182045+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 73311144234,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 85353,
    "failed_tables": 901,
    "held_tables": 150,
    "known_batch_tables": 87415,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 6729192747,
    "reused_parquet_tables": 1003,
    "running_tables": 8,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 8,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Planning eligible census tables; retained completed outputs are reused",
    "resource_deferred": 0,
    "disk_free_bytes": 10305736704,
    "available_bytes": 5892739072
  },
  "worker_checkpoint_utc": "2026-12-15T22:12:02.932330+00:00",
  "spending": {
    "run_usd": 16.8672398,
    "project_usd": 75.3977178,
    "project_pending_reservations_usd": 0
  }
}
```
