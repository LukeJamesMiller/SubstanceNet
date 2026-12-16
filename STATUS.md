# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T05:00:12.636685+00:00

**File processing:** ~98.99% (34643/34996); measured 2026-12-16T04:56:31.163736+00:00.

**Workers:** 1 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: waiting_for_work; 6 retained legacy reports awaiting review.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $59.60 / $100 run; $118.13 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 7, 'open': 599}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:55:12.354529+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| Blocked source files | 210 | +0 | 2026-12-16T04:56:31.163736+00:00 |
| File coverage | 98.99% | +0.0000 pp | 2026-12-16T04:56:31.163736+00:00 |
| Validated batch tables | 101,047 | +2 | 2026-12-16T05:00:11.841353+00:00 |
| Output records | 9,251,794,047 | +569,442 | 2026-12-16T05:00:11.841353+00:00 |
| Accounted Parquet bytes | 99.91 GiB | +0.03 GiB | 2026-12-16T05:00:11.841353+00:00 |
| Failed batch tables | 1,043 | -2 | 2026-12-16T05:00:11.841353+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T05:00:11.841353+00:00 |
| Active conversion workers | 1 | +0 | 2026-12-16T05:00:11.841353+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T05:00:12.804225+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T05:00:12.804225+00:00 |
| Primary free space | 13.17 GiB | -0.83 GiB | 2026-12-16T05:00:12.636685+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T05:00:12.636685+00:00 |
| Run charges | $59.6009 | +$1.5697 | 2026-12-16T05:00:12.649076+00:00 |
| Project charges | $118.1313 | +$1.5697 | 2026-12-16T05:00:12.649076+00:00 |
| Pending reservations | $0.5209 | -$0.4038 | 2026-12-16T05:00:12.649076+00:00 |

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
