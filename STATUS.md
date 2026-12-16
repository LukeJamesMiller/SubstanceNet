# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** stopped | **Observed UTC:** 2026-12-16T04:33:01.020687+00:00

**File processing:** ~98.79% (34573/34996); measured 2026-12-16T04:23:12.421834+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: stopped; 14 retained legacy reports awaiting review.

**Activity:** Review returned ACS patch against exact frozen archive edition and selector grain; admit a scoped pilot if proved.

**Issue:** None reported

**Budget:** $54.26 / $100 run; $112.79 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 3, 'open': 54}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:30:01.241159+00:00 (179.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,573 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Pending source files | 117 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Partial source files | 96 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Blocked source files | 210 | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| File coverage | 98.79% | not refreshed | 2026-12-16T04:23:12.421834+00:00 |
| Validated batch tables | 101,042 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Output records | 9,250,369,330 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Accounted Parquet bytes | 99.79 GiB | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Failed batch tables | 499 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T04:23:10.629594+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T04:33:01.020831+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T04:33:01.194792+00:00 |
| Returned repairs | 15 | -1 | 2026-12-16T04:33:01.194792+00:00 |
| Primary free space | 42.30 GiB | -0.00 GiB | 2026-12-16T04:33:01.020687+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T04:33:01.020687+00:00 |
| Run charges | $54.2550 | +$0.5748 | 2026-12-16T04:33:01.030444+00:00 |
| Project charges | $112.7855 | +$0.5748 | 2026-12-16T04:33:01.030444+00:00 |
| Pending reservations | $0.0000 | -$0.3685 | 2026-12-16T04:33:01.030444+00:00 |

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
