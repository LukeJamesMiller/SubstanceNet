# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-15T22:02:01.212944+00:00

**File processing:** ~69.56% (24516/35245); measured 2026-12-15T21:52:05.690818+00:00.

**Workers:** 8 active / 8 requested. Engineering: 0 active, 0 returned.

**Activity:** Converting eligible retained census tables across source families

**Issue:** The private master is readable in a production sample, but the full deliverable is not verified. The coordinated conversion operation is active and the assembler explicitly refuses to refresh the source map while conversion writes are active. AtlasPlus retry completion is not established. Retain the existing map and reconcile the pool's next terminal receipt before refreshing and verifying the companion.

**Budget:** $16.87 / $100 run; $75.40 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T21:57:00.309744+00:00 (300.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 24,516 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Pending source files | 9,295 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Partial source files | 599 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Blocked source files | 835 | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| File coverage | 69.56% | not refreshed | 2026-12-15T21:52:05.690818+00:00 |
| Validated batch tables | 85,367 | +140 | 2026-12-15T22:02:01.027270+00:00 |
| Output records | 6,346,697,636 | +53,557,526 | 2026-12-15T22:02:01.027270+00:00 |
| Accounted Parquet bytes | 65.27 GiB | +0.45 GiB | 2026-12-15T22:02:01.027270+00:00 |
| Failed batch tables | 724 | +19 | 2026-12-15T22:02:01.027270+00:00 |
| Held batch tables | 260 | -30 | 2026-12-15T22:02:01.027270+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-15T22:02:01.027270+00:00 |
| Active repair agents | 0 | +0 | 2026-12-15T22:02:01.229719+00:00 |
| Returned repairs | 0 | +0 | 2026-12-15T22:02:01.229719+00:00 |
| Primary free space | 79.23 GiB | -5.13 GiB | 2026-12-15T22:02:01.212944+00:00 |
| Data-volume free space | 12.05 GiB | +4.22 GiB | 2026-12-15T22:02:01.212944+00:00 |
| Run charges | $16.8672 | +$0.1385 | 2026-12-15T22:02:01.228488+00:00 |
| Project charges | $75.3977 | +$0.1385 | 2026-12-15T22:02:01.228488+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-15T22:02:01.228488+00:00 |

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
