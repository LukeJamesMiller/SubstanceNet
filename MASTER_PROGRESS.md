# SubstanceNet master progress

## Parquet master

**State:** reloading | **Observed UTC:** 2026-12-16T08:59:29.427185+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T08:58:53.118068+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: reloading (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **6 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 1 integrated, 4 validated.

**Repair policy:** read directions revision 56804ad11f79f8897257894f98d9b2a18ca60c5750cf58ad0aac73919e1f43ea at 2026-12-16T08:56:21.849253+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible; Controller activation requested: Pool settled and four historical fixes adjudicated. Activate CMS publisher adjudicator; preview and commit exact 59 originals then dispatch next compatible ACS cohort after reading c6afbac6 outcomes..

**Controller:** next-04.2-native-recovery; owner direction read: 56804ad11f79f8897257894f98d9b2a18ca60c5750cf58ad0aac73919e1f43ea.

**Activity:** Inspect cohort outcomes, commit matching previews before dispatching next cohort.

**Issue:** Controller activation requested: Pool settled and four historical fixes adjudicated. Activate CMS publisher adjudicator; preview and commit exact 59 originals then dispatch next compatible ACS cohort after reading c6afbac6 outcomes.

**Budget:** $91.26 / $100 run; $149.79 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 344, 'open': 270}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T08:57:03.112439+00:00 (146.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | +0 | 2026-12-16T08:58:53.118068+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T08:58:53.118068+00:00 |
| Partial source files | 27 | +0 | 2026-12-16T08:58:53.118068+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T08:58:53.118068+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T08:58:53.118068+00:00 |
| Validated batch tables | 101,374 | +26 | 2026-12-16T08:58:50.007591+00:00 |
| Output records | 9,344,933,398 | +7,417,202 | 2026-12-16T08:58:50.007591+00:00 |
| Accounted Parquet bytes | 112.02 GiB | +0.86 GiB | 2026-12-16T08:58:50.007591+00:00 |
| Failed batch tables | 717 | -18 | 2026-12-16T08:58:50.007591+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T08:58:50.007591+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-16T08:59:29.427328+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T08:59:29.586458+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T08:59:29.586458+00:00 |
| Primary free space | 6.83 GiB | -0.71 GiB | 2026-12-16T08:59:29.427185+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-16T08:59:29.427185+00:00 |
| Run charges | $91.2599 | +$1.1448 | 2026-12-16T08:59:29.440576+00:00 |
| Project charges | $149.7903 | +$1.1448 | 2026-12-16T08:59:29.440576+00:00 |
| Pending reservations | $0.3291 | -$0.4113 | 2026-12-16T08:59:29.440576+00:00 |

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
    "tables": null,
    "completed_percent": 99.03,
    "as_of": "2026-12-16T08:58:53.118068+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 120277969945,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93201,
    "failed_tables": 717,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9344933398,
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
  "worker_checkpoint_utc": "2026-12-16T08:58:50.007591+00:00",
  "spending": {
    "run_usd": 91.2598615,
    "project_usd": 149.7903395,
    "project_pending_reservations_usd": 0.329125
  }
}
```
