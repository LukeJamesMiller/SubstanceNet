# SubstanceNet master progress

## Parquet master

**State:** stopped | **Observed UTC:** 2026-12-16T18:42:39.515831+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T18:42:39.036793+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 2 returned; supervisor: stopped (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T18:42:39.073663+00:00) · returned · 49 selected IDs · validated 12, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **9 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176 at 2026-12-16T18:38:13.884070+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176.

**Activity:** Inspect actual 49-ID retry result; address row-56 headroom and refresh companion only when safe.

**Issue:** None reported

**Budget:** $102.63 / $130 run; $161.16 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 520, 'open': 96}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T18:42:17.491343+00:00 (22.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | +0 | 2026-12-16T18:42:39.036793+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T18:42:39.036793+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T18:42:39.036793+00:00 |
| Blocked source files | 197 | +0 | 2026-12-16T18:42:39.036793+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T18:42:39.036793+00:00 |
| Validated batch tables | 101,606 | +1 | 2026-12-16T18:42:37.230848+00:00 |
| Output records | 9,394,750,099 | +285,277 | 2026-12-16T18:42:37.230848+00:00 |
| Accounted Parquet bytes | 118.06 GiB | +0.07 GiB | 2026-12-16T18:42:37.230848+00:00 |
| Failed batch tables | 478 | +0 | 2026-12-16T18:42:37.230848+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T18:42:37.230848+00:00 |
| Active conversion workers | 0 | -1 | 2026-12-16T18:42:39.516006+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T18:42:39.688976+00:00 |
| Returned repairs | 4 | +0 | 2026-12-16T18:42:39.688976+00:00 |
| Primary free space | 1.04 GiB | -0.02 GiB | 2026-12-16T18:42:39.515831+00:00 |
| Data-volume free space | 1.77 GiB | +0.00 GiB | 2026-12-16T18:42:39.515831+00:00 |
| Run charges | $102.6320 | +$0.0449 | 2026-12-16T18:42:39.529935+00:00 |
| Project charges | $161.1625 | +$0.0449 | 2026-12-16T18:42:39.529935+00:00 |
| Pending reservations | $0.3291 | -$1.4056 | 2026-12-16T18:42:39.529935+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34644,
      "partial": 28,
      "pending": 115,
      "blocked": 197,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 27
    },
    "tables": {
      "catalog_table_ids": 120794,
      "with_output_evidence": 101443,
      "non_data_references": 18623,
      "blocked": 293,
      "adopted_outputs": 115,
      "direct_output_links": 9,
      "pending": 435,
      "without_matching_asset": 0,
      "conflicting_asset_ids": 0,
      "completed_journal_ids_outside_catalog": 48,
      "direct_link_ids_outside_catalog": 0
    },
    "completed_percent": 99.03,
    "as_of": "2026-12-16T18:42:39.036793+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 126768365061,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93433,
    "failed_tables": 478,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 7,
    "reader_work_remaining": null,
    "records_written": 9394750099,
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
  "worker_checkpoint_utc": "2026-12-16T18:42:37.230848+00:00",
  "spending": {
    "run_usd": 102.6320264,
    "project_usd": 161.1625044,
    "project_pending_reservations_usd": 0.329125
  }
}
```
