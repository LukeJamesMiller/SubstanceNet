# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T18:41:45.987450+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T18:39:28.995877+00:00.

**Workers:** 1 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T18:39:50.568034+00:00) · running · 49 selected IDs

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 1 conversion, 3 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176 at 2026-12-16T18:38:13.884070+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Resource admission: memory headroom 6108303360 bytes, next minimum 261001216; output headroom 269766656 bytes, next minimum 402653184; cache headroom 1365635072 bytes, next minimum 0; journal filesystem headroom 1365635072 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: b6db23aed704540623dde784688edfec87720ca01839c43b3fb1a8028dd04176.

**Activity:** Converting eligible retained census tables across source families

**Issue:** Resource admission: memory headroom 6108303360 bytes, next minimum 261001216; output headroom 269766656 bytes, next minimum 402653184; cache headroom 1365635072 bytes, next minimum 0; journal filesystem headroom 1365635072 bytes

**Budget:** $102.22 / $130 run; $160.75 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 518, 'open': 98}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T18:10:56.104502+00:00 (1849.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| Blocked source files | 197 | +0 | 2026-12-16T18:39:28.995877+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T18:39:28.995877+00:00 |
| Validated batch tables | 101,604 | +10 | 2026-12-16T18:41:45.780792+00:00 |
| Output records | 9,394,179,545 | +2,852,770 | 2026-12-16T18:41:45.780792+00:00 |
| Accounted Parquet bytes | 117.98 GiB | +0.16 GiB | 2026-12-16T18:41:45.780792+00:00 |
| Failed batch tables | 479 | -11 | 2026-12-16T18:41:45.780792+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T18:41:45.780792+00:00 |
| Active conversion workers | 1 | +1 | 2026-12-16T18:41:45.780792+00:00 |
| Active repair agents | 3 | +3 | 2026-12-16T18:41:46.152922+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T18:41:46.152922+00:00 |
| Primary free space | 1.13 GiB | +0.33 GiB | 2026-12-16T18:41:45.987450+00:00 |
| Data-volume free space | 1.77 GiB | -0.32 GiB | 2026-12-16T18:41:45.987450+00:00 |
| Run charges | $102.2233 | +$2.9174 | 2026-12-16T18:41:46.003851+00:00 |
| Project charges | $160.7537 | +$2.9174 | 2026-12-16T18:41:46.003851+00:00 |
| Pending reservations | $1.7072 | +$1.3780 | 2026-12-16T18:41:46.003851+00:00 |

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
