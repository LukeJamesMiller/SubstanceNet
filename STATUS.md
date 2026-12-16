# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T05:43:04.026443+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:41:47.542828+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: working; 6 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **27 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 1 validated.

**Repair policy:** read directions revision 25e25aa29067a63cdddd42abef3b21971e987601a3f56798795d08c8f771ca8e at 2026-12-16T05:38:03.964262+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Activity:** Inspect conversion admission receipt and prioritize validation requiring no new bulk writes while storage is constrained.

**Issue:** None reported

**Budget:** $68.50 / $100 run; $127.03 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 19, 'open': 586, 'deferred': 1}; queued conversions: 0.

Deferred P-925792b1a514: Q-058 (5/5 failed attempts).

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:38:03.640648+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T05:41:47.542828+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T05:41:47.542828+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T05:41:47.542828+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T05:41:47.542828+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T05:41:47.542828+00:00 |
| Validated batch tables | 101,059 | +0 | 2026-12-16T05:41:45.706449+00:00 |
| Output records | 9,255,210,699 | +0 | 2026-12-16T05:41:45.706449+00:00 |
| Accounted Parquet bytes | 99.96 GiB | +0.00 GiB | 2026-12-16T05:41:45.706449+00:00 |
| Failed batch tables | 1,032 | +0 | 2026-12-16T05:41:45.706449+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T05:41:45.706449+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T05:43:04.026572+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T05:43:04.184571+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T05:43:04.184571+00:00 |
| Primary free space | 8.34 GiB | -0.00 GiB | 2026-12-16T05:43:04.026443+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T05:43:04.026443+00:00 |
| Run charges | $68.4994 | +$0.5725 | 2026-12-16T05:43:04.076688+00:00 |
| Project charges | $127.0299 | +$0.5725 | 2026-12-16T05:43:04.076688+00:00 |
| Pending reservations | $0.4125 | +$0.4125 | 2026-12-16T05:43:04.076688+00:00 |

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
