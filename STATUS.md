# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** stopped | **Observed UTC:** 2026-12-16T05:28:35.691574+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:22:52.573566+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: stopped; 6 retained legacy reports awaiting review.

**Activity:** Review controller patch and verify the refreshed product checkpoint; preserve scope tracking on additional ACS retries.

**Issue:** None reported

**Budget:** $66.75 / $100 run; $125.28 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 19, 'open': 587}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:25:15.831284+00:00 (199.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T05:22:52.573566+00:00 |
| Validated batch tables | 101,059 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Output records | 9,255,210,699 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Accounted Parquet bytes | 99.96 GiB | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Failed batch tables | 1,032 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T05:22:50.776989+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T05:28:35.691687+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T05:28:35.823429+00:00 |
| Returned repairs | 7 | +1 | 2026-12-16T05:28:35.823429+00:00 |
| Primary free space | 9.14 GiB | -0.00 GiB | 2026-12-16T05:28:35.691574+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T05:28:35.691574+00:00 |
| Run charges | $66.7530 | +$0.7034 | 2026-12-16T05:28:35.701749+00:00 |
| Project charges | $125.2835 | +$0.7034 | 2026-12-16T05:28:35.701749+00:00 |
| Pending reservations | $0.0000 | -$1.0001 | 2026-12-16T05:28:35.701749+00:00 |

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
