# SubstanceNet master progress

## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T17:57:54.057969+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T17:53:37.651697+00:00.

**Workers:** 3 active / 8 requested. Engineering: 0 active, 3 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T17:51:46.718482+00:00) · running · 64 selected IDs

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 3 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc at 2026-12-16T17:43:33.523851+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Resource admission: memory headroom 4955623424 bytes, next minimum 251789312; output headroom 291528704 bytes, next minimum 402653184; cache headroom 291528704 bytes, next minimum 0; journal filesystem headroom 1706180608 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc.

**Activity:** Converting eligible retained census tables across source families

**Issue:** Resource admission: memory headroom 4955623424 bytes, next minimum 251789312; output headroom 291528704 bytes, next minimum 402653184; cache headroom 291528704 bytes, next minimum 0; journal filesystem headroom 1706180608 bytes

**Budget:** $97.67 / $100 run; $156.20 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 472, 'open': 143}; queued conversions: 5.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T17:57:23.776784+00:00 (30.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Validated batch tables | 101,504 | +3 | 2026-12-16T17:57:53.814485+00:00 |
| Output records | 9,382,019,408 | +855,831 | 2026-12-16T17:57:53.814485+00:00 |
| Accounted Parquet bytes | 116.63 GiB | +0.22 GiB | 2026-12-16T17:57:53.814485+00:00 |
| Failed batch tables | 577 | -2 | 2026-12-16T17:57:53.814485+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T17:57:53.814485+00:00 |
| Active conversion workers | 3 | -1 | 2026-12-16T17:57:53.814485+00:00 |
| Active repair agents | 0 | -2 | 2026-12-16T17:57:54.242635+00:00 |
| Returned repairs | 5 | +2 | 2026-12-16T17:57:54.242635+00:00 |
| Primary free space | 1.89 GiB | -0.22 GiB | 2026-12-16T17:57:54.057969+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T17:57:54.057969+00:00 |
| Run charges | $97.6661 | +$0.1107 | 2026-12-16T17:57:54.072880+00:00 |
| Project charges | $156.1966 | +$0.1107 | 2026-12-16T17:57:54.072880+00:00 |
| Pending reservations | $1.9222 | +$0.6096 | 2026-12-16T17:57:54.072880+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34644,
      "partial": 27,
      "pending": 115,
      "blocked": 198,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 27
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101299,
      "non_data_references": 18623,
      "blocked": 429,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 443,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T17:53:37.651697+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 125230680745,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93331,
    "failed_tables": 577,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9382019408,
    "reused_parquet_tables": 8173,
    "running_tables": 3,
    "unknown_size_receipts": 0,
    "usable_structured_tables": null
  },
  "resources": {
    "active_workers": 3,
    "configured_workers": 8,
    "requested_workers": 8,
    "throttling_reason": "Resource admission: memory headroom 4955623424 bytes, next minimum 251789312; output headroom 291528704 bytes, next minimum 402653184; cache headroom 291528704 bytes, next minimum 0; journal filesystem headroom 1706180608 bytes",
    "resource_deferred": 0,
    "disk_free_bytes": 2243051520,
    "available_bytes": 6233681920
  },
  "worker_checkpoint_utc": "2026-12-16T17:57:53.814485+00:00",
  "spending": {
    "run_usd": 97.6660907,
    "project_usd": 156.1965687,
    "project_pending_reservations_usd": 1.922225
  }
}
```
