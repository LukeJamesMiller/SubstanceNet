# SubstanceNet master progress

## Parquet master

**State:** reloading | **Observed UTC:** 2026-12-16T08:07:53.853201+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T08:07:47.904823+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: reloading (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **19 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 1 integrated, 0 validated.

**Repair policy:** read directions revision 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565 at 2026-12-16T07:46:53.374003+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible; Controller activation requested: Activate tested historical adjudication tool at settled boundary; preserve run, reservations and ACS receipts..

**Controller:** next-04.2-native-recovery; owner direction read: 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565.

**Activity:** Check exact cohort outcomes, continue eligible ACS batches, review adjudication patch and refresh companion at idle boundary.

**Issue:** Controller activation requested: Activate tested historical adjudication tool at settled boundary; preserve run, reservations and ACS receipts.

**Budget:** $82.09 / $100 run; $140.62 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 256, 'open': 355}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T08:07:14.724834+00:00 (39.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T08:07:47.904823+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T08:07:47.904823+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T08:07:47.904823+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T08:07:47.904823+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T08:07:47.904823+00:00 |
| Validated batch tables | 101,288 | +6 | 2026-12-16T08:07:46.199851+00:00 |
| Output records | 9,320,411,808 | +1,708,326 | 2026-12-16T08:07:46.199851+00:00 |
| Accounted Parquet bytes | 109.15 GiB | +0.29 GiB | 2026-12-16T08:07:46.199851+00:00 |
| Failed batch tables | 803 | +0 | 2026-12-16T08:07:46.199851+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T08:07:46.199851+00:00 |
| Active conversion workers | 0 | -6 | 2026-12-16T08:07:53.853321+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T08:07:54.012193+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T08:07:54.012193+00:00 |
| Primary free space | 20.52 GiB | -0.16 GiB | 2026-12-16T08:07:53.853201+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-16T08:07:53.853201+00:00 |
| Run charges | $82.0917 | +$0.1808 | 2026-12-16T08:07:53.865929+00:00 |
| Project charges | $140.6221 | +$0.1808 | 2026-12-16T08:07:53.865929+00:00 |
| Pending reservations | $0.3291 | -$0.4648 | 2026-12-16T08:07:53.865929+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)

## Supporting counts

```json
{
  "coverage": {
    "files": {
      "completed": 34643,
      "partial": 28,
      "pending": 115,
      "blocked": 198,
      "total": 34984,
      "non_data_references": 31621,
      "catalog_asset_ids": 66605,
      "without_table_entries": 6,
      "missing_reader_or_table_mapping": 25,
      "partial_with_blocked_tables": 28
    },
    "tables": null,
    "completed_percent": 99.03,
    "as_of": "2026-12-16T08:07:47.904823+00:00",
    "basis": "Exact census table_id to asset_id join. A file is complete when every non-reference native table has a retained canonical validated receipt or an existing reconciled output link. Private-pilot attempts add no coverage; canonical adoptions retain the same task identity."
  },
  "counts": {
    "bytes_written": 117199583776,
    "concrete_conversion_exceptions": 0,
    "converted_tables": 93115,
    "failed_tables": 803,
    "held_tables": 33,
    "known_batch_tables": 102124,
    "output_written_tables": 0,
    "pending_batch_tables": 0,
    "reader_work_remaining": null,
    "records_written": 9320411808,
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
  "worker_checkpoint_utc": "2026-12-16T08:07:46.199851+00:00",
  "spending": {
    "run_usd": 82.0916626,
    "project_usd": 140.6221406,
    "project_pending_reservations_usd": 0.329125
  }
}
```
