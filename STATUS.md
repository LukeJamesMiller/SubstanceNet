# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T03:39:54.958336+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T03:34:55.893358+00:00.

**Workers:** 1 active / 1 requested. Engineering: 0 active, 0 returned; supervisor: waiting_for_work; 21 retained legacy reports awaiting review.

**Activity:** Converting eligible retained census tables across source families

**Issue:** Planning eligible census tables; retained completed outputs are reused

**Budget:** $48.73 / $100 run; $107.26 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'open': 54, 'resolved': 1}; queued conversions: 2.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T03:34:54.675196+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| Partial source files | 102 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| Blocked source files | 212 | +0 | 2026-12-16T03:34:55.893358+00:00 |
| File coverage | 98.77% | +0.0000 pp | 2026-12-16T03:34:55.893358+00:00 |
| Validated batch tables | 100,608 | +104 | 2026-12-16T03:39:54.815494+00:00 |
| Output records | 9,099,113,830 | +24,384,522 | 2026-12-16T03:39:54.815494+00:00 |
| Accounted Parquet bytes | 95.08 GiB | +0.60 GiB | 2026-12-16T03:39:54.815494+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T03:39:54.815494+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T03:39:54.815494+00:00 |
| Active conversion workers | 1 | +0 | 2026-12-16T03:39:54.815494+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T03:39:55.123132+00:00 |
| Returned repairs | 21 | +0 | 2026-12-16T03:39:55.123132+00:00 |
| Primary free space | 50.28 GiB | -0.64 GiB | 2026-12-16T03:39:54.958336+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T03:39:54.958336+00:00 |
| Run charges | $48.7294 | +$0.0000 | 2026-12-16T03:39:54.970014+00:00 |
| Project charges | $107.2599 | +$0.0000 | 2026-12-16T03:39:54.970014+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T03:39:54.970014+00:00 |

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
