# SubstanceNet master progress

## Parquet master

**State:** reloading | **Observed UTC:** 2026-12-16T19:29:31.303260+00:00

**File processing:** ~99.09% (34664/34984); measured 2026-12-16T19:17:58.375813+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: reloading (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Repair mode:** Solve blockers; **13 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 1 integrated, 0 validated.

**Repair policy:** read directions revision 79494614d896e1bc4806a38a2e4ad9c733377389aabe20b84200afa30dddffdc at 2026-12-16T19:07:15.641500+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Controller activation requested: Activate tested CMS private occurrence verification in installed controller; idle pool and engineering returns settled. Preserve current run..

**Controller:** next-04.3-native-recovery; owner direction read: 79494614d896e1bc4806a38a2e4ad9c733377389aabe20b84200afa30dddffdc.

**Activity:** Record validated for cms-private-occurrence-links-2017-2018-v1 after reload, reconcile controller fix, address measured 235 MiB primary headroom. Do not force transport cleanup.

**Issue:** Controller activation requested: Activate tested CMS private occurrence verification in installed controller; idle pool and engineering returns settled. Preserve current run.

**Budget:** $108.61 / $130 run; $167.14 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 520, 'open': 97}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T19:27:15.765683+00:00 (135.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,664 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Blocked source files | 177 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| File coverage | 99.09% | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Validated batch tables | 101,606 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Output records | 9,394,750,099 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Accounted Parquet bytes | 118.06 GiB | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Failed batch tables | 478 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T19:29:31.303448+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T19:29:31.483590+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T19:29:31.483590+00:00 |
| Primary free space | 0.23 GiB | -0.00 GiB | 2026-12-16T19:29:31.303260+00:00 |
| Data-volume free space | 1.77 GiB | +0.00 GiB | 2026-12-16T19:29:31.303260+00:00 |
| Run charges | $108.6055 | +$0.7761 | 2026-12-16T19:29:31.317665+00:00 |
| Project charges | $167.1360 | +$0.7761 | 2026-12-16T19:29:31.317665+00:00 |
| Pending reservations | $0.3291 | -$0.4750 | 2026-12-16T19:29:31.317665+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "blocked": 177,
      "catalog_asset_ids": 66605,
      "completed": 34664,
      "missing_reader_or_table_mapping": 25,
      "non_data_references": 31621,
      "partial": 28,
      "partial_with_blocked_tables": 27,
      "pending": 115,
      "total": 34984,
      "without_table_entries": 6
    },
    "tables": {
      "adopted_outputs": 115,
      "blocked": 273,
      "catalog_table_ids": 120794,
      "completed_journal_ids_outside_catalog": 48,
      "conflicting_asset_ids": 0,
      "direct_link_ids_outside_catalog": 0,
      "direct_output_links": 29,
      "non_data_references": 18623,
      "pending": 435,
      "with_output_evidence": 101463,
      "without_matching_asset": 0
    },
    "completed_percent": 99.09,
    "as_of": "2026-12-16T19:17:58.375813+00:00",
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
    "run_usd": 108.6054742,
    "project_usd": 167.1359522,
    "project_pending_reservations_usd": 0.329125
  }
}
```
