# SubstanceNet status

<!-- substancenet-master:start -->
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
