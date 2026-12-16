# SubstanceNet master progress

## Parquet master

**State:** waiting_for_owner | **Observed UTC:** 2026-12-16T20:02:08.196588+00:00

**File processing:** ~99.09% (34664/34984); measured 2026-12-16T19:17:58.375813+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: waiting_for_owner (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Repair mode:** Solve blockers; **12 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 540a340d1d58e392e5c44e39f463294c863179cde2d0cf42bab5d6cca1ecebb3 at 2026-12-16T19:47:08.066303+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Q-060 requests an orderly offline maintenance window or independent primary working space. Both service locks are held. The reviewed Git-recoverable worktree subset represents 1.34 GiB; zero bytes were released. Primary free space was 241,025,024 bytes, below the 512 MiB row-56 threshold. No conversion workers are active. Preserve and resume the exact 54-table intent after checking actual headroom. The private checkpoint remains incomplete: 34,664/34,984 files complete and 708 missing native locators..

**Controller:** next-04.3-native-recovery; owner direction read: 540a340d1d58e392e5c44e39f463294c863179cde2d0cf42bab5d6cca1ecebb3.

**Activity:** Resume exact queued row-56 receipt after authorized maintenance and peak-space check.

**Issue:** Q-060 requests an orderly offline maintenance window or independent primary working space. Both service locks are held. The reviewed Git-recoverable worktree subset represents 1.34 GiB; zero bytes were released. Primary free space was 241,025,024 bytes, below the 512 MiB row-56 threshold. No conversion workers are active. Preserve and resume the exact 54-table intent after checking actual headroom. The private checkpoint remains incomplete: 34,664/34,984 files complete and 708 missing native locators.

**Budget:** $111.31 / $130 run; $169.84 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 520, 'open': 97}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T19:57:07.892769+00:00 (300.3s; previous GitHub report)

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
| Active conversion workers | 0 | +0 | 2026-12-16T20:02:08.196802+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T20:02:08.369755+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T20:02:08.369755+00:00 |
| Primary free space | 0.22 GiB | -0.00 GiB | 2026-12-16T20:02:08.196588+00:00 |
| Data-volume free space | 1.77 GiB | +0.00 GiB | 2026-12-16T20:02:08.196588+00:00 |
| Run charges | $111.3071 | +$0.0315 | 2026-12-16T20:02:08.211586+00:00 |
| Project charges | $169.8376 | +$0.0315 | 2026-12-16T20:02:08.211586+00:00 |
| Pending reservations | $0.3291 | -$1.0791 | 2026-12-16T20:02:08.211586+00:00 |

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
    "run_usd": 111.3071492,
    "project_usd": 169.8376272,
    "project_pending_reservations_usd": 0.329125
  }
}
```
