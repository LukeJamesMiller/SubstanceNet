# SubstanceNet status

<!-- substancenet-master:start -->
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
