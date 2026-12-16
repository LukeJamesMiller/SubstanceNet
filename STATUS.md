# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T07:57:14.049050+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T07:55:28.885956+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **18 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565 at 2026-12-16T07:46:53.374003+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565.

**Activity:** Check exact cohort outcomes, continue eligible ACS batches, review adjudication patch and refresh companion at idle boundary.

**Issue:** None reported

**Budget:** $80.59 / $100 run; $139.12 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 192, 'open': 419}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T07:52:13.494887+00:00 (300.6s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T07:55:28.885956+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T07:55:28.885956+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T07:55:28.885956+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T07:55:28.885956+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T07:55:28.885956+00:00 |
| Validated batch tables | 101,224 | +34 | 2026-12-16T07:55:26.843999+00:00 |
| Output records | 9,302,189,664 | +9,680,514 | 2026-12-16T07:55:26.843999+00:00 |
| Accounted Parquet bytes | 106.58 GiB | +1.79 GiB | 2026-12-16T07:55:26.843999+00:00 |
| Failed batch tables | 867 | -26 | 2026-12-16T07:55:26.843999+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T07:55:26.843999+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-16T07:57:14.049180+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T07:57:14.207182+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T07:57:14.207182+00:00 |
| Primary free space | 23.94 GiB | -1.68 GiB | 2026-12-16T07:57:14.049050+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T07:57:14.049050+00:00 |
| Run charges | $80.5861 | +$0.8992 | 2026-12-16T07:57:14.063097+00:00 |
| Project charges | $139.1166 | +$0.8992 | 2026-12-16T07:57:14.063097+00:00 |
| Pending reservations | $0.5080 | +$0.5080 | 2026-12-16T07:57:14.063097+00:00 |

File coverage uses cached census-to-output metadata; “not refreshed” is not zero advancement. Batch counts include retained/adopted outputs and are not unique file counts. Negative deltas record actual corrections or reclassification.

[Detailed progress](MASTER_PROGRESS.md) · [Questions](QUESTIONS.md) · [Overrides](OVERRIDES.md)
<!-- substancenet-master:end -->

## Collection context

Build source-native Parquet, indexed provenance and the linked release package from the closed `first-2025-12` collection. Frozen evidence: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`. The collection has 55 selected sources, including 54 data-bearing sources and the documented NPPES exclusion.

The dashboard above reports the saved checkpoint. Detailed batch counts, canonical coverage, provenance, access and package readiness are separate measures.

[Launch and monitoring](MASTER.md) · [December 15 runtime repair](docs/master/RUNTIME_REPAIR_20261215.md) · [Full master contract](protocols/parquet_master_handoff.md)

## Completed stages

- Collection closeout: December 12, 2026. [Dispositions](collection_records/execution/collection-closeout.json).
- Census: `20261213T174700Z-census-936e0976`, complete with limitations. 55 sources assessed, 120,794 native table/partition records, 245,467 source-qualified fields. These are inventory counts. [Manifest](census/first-2025-12/MANIFEST.json).
- Storage cleanup: `44f47fb56c17eb047092`, complete. All 179,256 inventoried files preserved off-host. [Restoration index](storage/cleanup/44f47fb56c17eb047092/AUDIT.json).

The [previous status](docs/history/pre-master-20261214/STATUS.md) retains the final census and cleanup reporting. Their historical flags do not reopen those tasks.
