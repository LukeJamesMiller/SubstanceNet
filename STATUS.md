# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T05:20:15.073670+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:18:36.506473+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working; 6 retained legacy reports awaiting review.

**Activity:** Recovering completed receipts: row-36-gzip

**Issue:** Recovering completed receipts: row-36-gzip

**Budget:** $64.95 / $100 run; $123.49 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 17, 'open': 589}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:15:14.398060+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T05:18:36.506473+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T05:18:36.506473+00:00 |
| Validated batch tables | 101,057 | +2 | 2026-12-16T05:20:14.463843+00:00 |
| Output records | 9,254,641,257 | +569,442 | 2026-12-16T05:20:14.463843+00:00 |
| Accounted Parquet bytes | 99.95 GiB | +0.01 GiB | 2026-12-16T05:20:14.463843+00:00 |
| Failed batch tables | 1,034 | -2 | 2026-12-16T05:20:14.463843+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T05:20:14.463843+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T05:20:14.463843+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T05:20:15.222596+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T05:20:15.222596+00:00 |
| Primary free space | 9.16 GiB | -0.02 GiB | 2026-12-16T05:20:15.073670+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T05:20:15.073670+00:00 |
| Run charges | $64.9549 | +$1.1132 | 2026-12-16T05:20:15.085135+00:00 |
| Project charges | $123.4853 | +$1.1132 | 2026-12-16T05:20:15.085135+00:00 |
| Pending reservations | $0.4648 | -$0.0217 | 2026-12-16T05:20:15.085135+00:00 |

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
