# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** reloading | **Observed UTC:** 2026-12-16T07:37:07.503635+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T07:36:59.971703+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: reloading (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **24 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 2 integrated, 0 validated.

**Repair policy:** read directions revision c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448 at 2026-12-16T07:27:36.186207+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible; Controller activation requested: Exact canonical receipt settled; activate tested bounded failed-cohort selector and row-59 reference resolver without resetting run..

**Controller:** next-04.2-native-recovery; owner direction read: c3d6f49e232aa924ed3c86d2cdd26839bbe6f39749002279965f16c0f4be6448.

**Activity:** Use failed_cohort family row-47-acs-native-sequence, error_literals ['20175al','does not match its native schema'], limit 64. Check exact row-59 disposition and native outcomes of ab6e46a4f0914297bcc23882053d9153.

**Issue:** Controller activation requested: Exact canonical receipt settled; activate tested bounded failed-cohort selector and row-59 reference resolver without resetting run.

**Budget:** $76.13 / $100 run; $134.66 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 61, 'open': 549}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T07:35:10.729896+00:00 (116.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T07:36:59.971703+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T07:36:59.971703+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T07:36:59.971703+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T07:36:59.971703+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T07:36:59.971703+00:00 |
| Validated batch tables | 101,096 | +16 | 2026-12-16T07:36:57.844841+00:00 |
| Output records | 9,265,745,376 | +4,555,536 | 2026-12-16T07:36:57.844841+00:00 |
| Accounted Parquet bytes | 101.01 GiB | +0.72 GiB | 2026-12-16T07:36:57.844841+00:00 |
| Failed batch tables | 995 | -8 | 2026-12-16T07:36:57.844841+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T07:36:57.844841+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-16T07:37:07.503778+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T07:37:07.663201+00:00 |
| Returned repairs | 3 | -1 | 2026-12-16T07:37:07.663201+00:00 |
| Primary free space | 29.63 GiB | -0.74 GiB | 2026-12-16T07:37:07.503635+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T07:37:07.503635+00:00 |
| Run charges | $76.1335 | +$0.5600 | 2026-12-16T07:37:07.516461+00:00 |
| Project charges | $134.6640 | +$0.5600 | 2026-12-16T07:37:07.516461+00:00 |
| Pending reservations | $0.0000 | -$2.0597 | 2026-12-16T07:37:07.516461+00:00 |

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
