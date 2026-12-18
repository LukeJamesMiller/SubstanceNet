# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-18T22:26:20.855143+00:00

**File processing:** ~99.92% (34948/34977); measured 2026-12-18T22:26:09.783139+00:00.

**Workers:** 0 active / 2 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-18T22:26:16.869329+00:00) · running · 2 selected IDs

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Recovering completed receipts: row-36-gzip.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Recovering completed receipts: row-36-gzip

**Issue:** Recovering completed receipts: row-36-gzip

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 630, 'open': 22}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T22:26:13.023548+00:00 (7.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,948 | not refreshed | 2026-12-18T22:26:09.783139+00:00 |
| Pending source files | 13 | not refreshed | 2026-12-18T22:26:09.783139+00:00 |
| Partial source files | 10 | not refreshed | 2026-12-18T22:26:09.783139+00:00 |
| Blocked source files | 6 | not refreshed | 2026-12-18T22:26:09.783139+00:00 |
| File coverage | 99.92% | not refreshed | 2026-12-18T22:26:09.783139+00:00 |
| Validated batch tables | 102,249 | +0 | 2026-12-18T22:26:19.457535+00:00 |
| Output records | 9,654,113,700 | +0 | 2026-12-18T22:26:19.457535+00:00 |
| Accounted Parquet bytes | 137.86 GiB | +0.00 GiB | 2026-12-18T22:26:19.457535+00:00 |
| Failed batch tables | 248 | +0 | 2026-12-18T22:26:19.457535+00:00 |
| Held batch tables | 20 | +0 | 2026-12-18T22:26:19.457535+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-18T22:26:19.457535+00:00 |
| Active repair agents | 0 | +0 | 2026-12-18T22:26:21.006965+00:00 |
| Returned repairs | 0 | +0 | 2026-12-18T22:26:21.006965+00:00 |
| Primary free space | 10.71 GiB | +4.16 GiB | 2026-12-18T22:26:20.855143+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-18T22:26:20.855143+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-18T22:26:20.874605+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-18T22:26:20.874605+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-18T22:26:20.874605+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 6,
      "catalog_asset_ids": 66605,
      "completed": 34948,
      "missing_reader_or_table_mapping": 6,
      "non_data_references": 31628,
      "partial": 10,
      "partial_with_blocked_tables": 1,
      "pending": 13,
      "total": 34977,
      "without_table_entries": 1
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 8,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18658,
      "pending": 22,
      "with_output_evidence": 102106,
      "without_matching_asset": 0
    },
    "completed_percent": 99.92,
    "as_of": "2026-12-18T22:26:09.783139+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 148027562920,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 94076,
    "failed_tables": 248,
    "held_tables": 20,
    "known_batch_tables": 102517,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9654113700,
    "reused_parquet_tables": 8173,
    "running_tables": 0,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 0,
    "configured_workers": 8,
    "requested_workers": 2,
    "throttling_reason": "Recovering completed receipts: row-36-gzip",
    "resource_deferred": null,
    "disk_free_bytes": 2242560000,
    "available_bytes": 7426060288
  },
  "worker_checkpoint_utc": "2026-12-18T22:26:19.457535+00:00",
  "spending": {
    "run_usd": 205.8233808,
    "project_usd": 264.3538588,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
