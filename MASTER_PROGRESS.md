# SubstanceNet master progress

## Parquet master

**State:** conversion_returned | **Observed UTC:** 2026-12-19T00:52:28.637044+00:00

**File processing:** ~99.99% (34975/34976); measured 2026-12-19T00:52:25.212791+00:00.

**Workers:** 0 active / 1 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-19T00:52:25.250741+00:00) · returned · 1 selected IDs · validated 1, failed 0, held 0, interrupted 0, 0 pilots, 0 spot checks, 0 mismatches

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** conversion_returned

**Issue:** None reported

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 639, 'open': 13}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-19T00:52:22.015851+00:00 (6.6s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,975 | +1 | 2026-12-19T00:52:25.212791+00:00 |
| Pending source files | 1 | +0 | 2026-12-19T00:52:25.212791+00:00 |
| Partial source files | 0 | -1 | 2026-12-19T00:52:25.212791+00:00 |
| Blocked source files | 0 | +0 | 2026-12-19T00:52:25.212791+00:00 |
| File coverage | 100.00% | +0.0029 pp | 2026-12-19T00:52:25.212791+00:00 |
| Validated batch tables | 102,270 | not refreshed | 2026-12-19T00:52:21.664168+00:00 |
| Output records | 10,096,891,061 | not refreshed | 2026-12-19T00:52:21.664168+00:00 |
| Accounted Parquet bytes | 145.93 GiB | not refreshed | 2026-12-19T00:52:21.664168+00:00 |
| Failed batch tables | 247 | not refreshed | 2026-12-19T00:52:21.664168+00:00 |
| Held batch tables | 20 | not refreshed | 2026-12-19T00:52:21.664168+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-19T00:52:28.637227+00:00 |
| Active repair agents | 0 | +0 | 2026-12-19T00:52:28.776431+00:00 |
| Returned repairs | 0 | +0 | 2026-12-19T00:52:28.776431+00:00 |
| Primary free space | 2.62 GiB | -0.00 GiB | 2026-12-19T00:52:28.637044+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-19T00:52:28.637044+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-19T00:52:28.657549+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-19T00:52:28.657549+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-19T00:52:28.657549+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34975,
      "partial": 0,
      "pending": 1,
      "blocked": 0,
      "total": 34976,
      "non_data_references": 31629,
      "catalog_asset_ids": 66605,
      "without_table_entries": 0,
      "missing_reader_or_table_mapping": 0,
      "partial_with_blocked_tables": 0
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 102135,
      "non_data_references": 18658,
      "blocked": 0,
      "adopted_outputs": 115,
      "direct_output_links": 37,
      "pending": 1,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.99,
    "as_of": "2026-12-19T00:52:25.212791+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 156695472561,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 94097,
    "failed_tables": 247,
    "held_tables": 20,
    "known_batch_tables": 102537,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 10096891061,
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
  "worker_checkpoint_utc": "2026-12-19T00:52:21.664168+00:00",
  "spending": {
    "run_usd": 205.8233808,
    "project_usd": 264.3538588,
    "project_pending_reservations_usd": 2.7128449999999997
  }
}
```
