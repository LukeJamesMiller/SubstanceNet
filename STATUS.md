# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T17:57:54.057969+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T17:53:37.651697+00:00.

**Workers:** 3 active / 8 requested. Engineering: 0 active, 3 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T17:51:46.718482+00:00) · running · 64 selected IDs

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 3 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc at 2026-12-16T17:43:33.523851+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Resource admission: memory headroom 4955623424 bytes, next minimum 251789312; output headroom 291528704 bytes, next minimum 402653184; cache headroom 291528704 bytes, next minimum 0; journal filesystem headroom 1706180608 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: 4bf854e17919ba9ed00c2354db6777f185c467c505ad5fbc1acfecef6c5565bc.

**Activity:** Converting eligible retained census tables across source families

**Issue:** Resource admission: memory headroom 4955623424 bytes, next minimum 251789312; output headroom 291528704 bytes, next minimum 402653184; cache headroom 291528704 bytes, next minimum 0; journal filesystem headroom 1706180608 bytes

**Budget:** $97.67 / $100 run; $156.20 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 472, 'open': 143}; queued conversions: 5.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T17:57:23.776784+00:00 (30.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T17:53:37.651697+00:00 |
| Validated batch tables | 101,504 | +3 | 2026-12-16T17:57:53.814485+00:00 |
| Output records | 9,382,019,408 | +855,831 | 2026-12-16T17:57:53.814485+00:00 |
| Accounted Parquet bytes | 116.63 GiB | +0.22 GiB | 2026-12-16T17:57:53.814485+00:00 |
| Failed batch tables | 577 | -2 | 2026-12-16T17:57:53.814485+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T17:57:53.814485+00:00 |
| Active conversion workers | 3 | -1 | 2026-12-16T17:57:53.814485+00:00 |
| Active repair agents | 0 | -2 | 2026-12-16T17:57:54.242635+00:00 |
| Returned repairs | 5 | +2 | 2026-12-16T17:57:54.242635+00:00 |
| Primary free space | 1.89 GiB | -0.22 GiB | 2026-12-16T17:57:54.057969+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T17:57:54.057969+00:00 |
| Run charges | $97.6661 | +$0.1107 | 2026-12-16T17:57:54.072880+00:00 |
| Project charges | $156.1966 | +$0.1107 | 2026-12-16T17:57:54.072880+00:00 |
| Pending reservations | $1.9222 | +$0.6096 | 2026-12-16T17:57:54.072880+00:00 |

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
