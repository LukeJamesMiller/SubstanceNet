# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:42:15.013644+00:00

**File processing:** ~98.31% (34418/35010); measured 2026-12-15T23:38:36.536849+00:00.

**Workers:** 8 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $39.26 / $100 run; $97.79 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:37:14.277599+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,418 | +416 | 2026-12-15T23:38:36.536849+00:00 |
| Pending source files | 118 | +0 | 2026-12-15T23:38:36.536849+00:00 |
| Partial source files | 218 | -414 | 2026-12-15T23:38:36.536849+00:00 |
| Blocked source files | 256 | -2 | 2026-12-15T23:38:36.536849+00:00 |
| File coverage | 98.31% | +1.1882 pp | 2026-12-15T23:38:36.536849+00:00 |
| Validated batch tables | 98,943 | +19 | 2026-12-15T23:42:14.216768+00:00 |
| Output records | 8,856,468,624 | +3,080,099 | 2026-12-15T23:42:14.216768+00:00 |
| Accounted Parquet bytes | 84.30 GiB | +0.24 GiB | 2026-12-15T23:42:14.216768+00:00 |
| Failed batch tables | 507 | -27 | 2026-12-15T23:42:14.216768+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:42:14.216768+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-15T23:42:14.216768+00:00 |
| Active repair agents | 2 | +1 | 2026-12-15T23:42:15.135188+00:00 |
| Returned repairs | 1 | -1 | 2026-12-15T23:42:15.135188+00:00 |
| Primary free space | 64.27 GiB | -0.95 GiB | 2026-12-15T23:42:15.013644+00:00 |
| Data-volume free space | 4.06 GiB | -1.22 GiB | 2026-12-15T23:42:15.013644+00:00 |
| Run charges | $39.2584 | +$0.8733 | 2026-12-15T23:42:15.063086+00:00 |
| Project charges | $97.7889 | +$0.8733 | 2026-12-15T23:42:15.063086+00:00 |
| Pending reservations | $0.3387 | -$0.4477 | 2026-12-15T23:42:15.063086+00:00 |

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
