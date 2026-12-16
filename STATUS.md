# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T05:10:13.842638+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:09:39.570946+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working; 6 retained legacy reports awaiting review.

**Activity:** Review controller patch and verify the refreshed product checkpoint; preserve scope tracking on additional ACS retries.

**Issue:** None reported

**Budget:** $62.40 / $100 run; $120.94 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 14, 'open': 592}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:05:13.465665+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T05:09:39.570946+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T05:09:39.570946+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T05:09:39.570946+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T05:09:39.570946+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T05:09:39.570946+00:00 |
| Validated batch tables | 101,054 | +5 | 2026-12-16T05:09:37.673329+00:00 |
| Output records | 9,253,787,094 | +1,423,605 | 2026-12-16T05:09:37.673329+00:00 |
| Accounted Parquet bytes | 99.93 GiB | +0.01 GiB | 2026-12-16T05:09:37.673329+00:00 |
| Failed batch tables | 1,037 | -5 | 2026-12-16T05:09:37.673329+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T05:09:37.673329+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T05:10:13.842747+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T05:10:13.990259+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T05:10:13.990259+00:00 |
| Primary free space | 10.02 GiB | -1.55 GiB | 2026-12-16T05:10:13.842638+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T05:10:13.842638+00:00 |
| Run charges | $62.4049 | +$1.4508 | 2026-12-16T05:10:13.852714+00:00 |
| Project charges | $120.9354 | +$1.4508 | 2026-12-16T05:10:13.852714+00:00 |
| Pending reservations | $0.4319 | -$0.5018 | 2026-12-16T05:10:13.852714+00:00 |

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
