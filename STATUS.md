# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** starting | **Observed UTC:** 2026-12-16T18:38:13.433630+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T18:07:26.588856+00:00.

**Workers:** 0 active / 8 requested. Engineering: deterministic only; 2 retained legacy reports awaiting review.

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176 at 2026-12-16T18:38:13.884070+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176.

**Activity:** starting

**Issue:** None reported

**Budget:** $99.31 / $130 run; $157.84 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 508, 'open': 107}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T18:10:56.104502+00:00 (1637.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Blocked source files | 197 | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T18:07:26.588856+00:00 |
| Validated batch tables | 101,594 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Output records | 9,391,326,775 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Accounted Parquet bytes | 117.82 GiB | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Failed batch tables | 490 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T18:07:24.771498+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T18:38:13.433906+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T18:38:13.607932+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T18:38:13.607932+00:00 |
| Primary free space | 0.79 GiB | -0.00 GiB | 2026-12-16T18:38:13.433630+00:00 |
| Data-volume free space | 2.09 GiB | +0.00 GiB | 2026-12-16T18:38:13.433630+00:00 |
| Run charges | $99.3059 | +$0.0000 | 2026-12-16T18:38:13.447928+00:00 |
| Project charges | $157.8363 | +$0.0000 | 2026-12-16T18:38:13.447928+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T18:38:13.447928+00:00 |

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
