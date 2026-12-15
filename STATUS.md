# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:52:15.800976+00:00

**File processing:** ~98.41% (34452/35010); measured 2026-12-15T23:47:23.653507+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 3 returned; supervisor: working.

**Activity:** Review storage repair and stage row-47 admission within measured headroom; integrate CMS and row-56 findings when returned.

**Issue:** None reported

**Budget:** $43.01 / $100 run; $101.54 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:47:15.685007+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,452 | +4 | 2026-12-15T23:47:23.653507+00:00 |
| Pending source files | 118 | +0 | 2026-12-15T23:47:23.653507+00:00 |
| Partial source files | 214 | -4 | 2026-12-15T23:47:23.653507+00:00 |
| Blocked source files | 226 | +0 | 2026-12-15T23:47:23.653507+00:00 |
| File coverage | 98.41% | +0.0114 pp | 2026-12-15T23:47:23.653507+00:00 |
| Validated batch tables | 99,778 | +0 | 2026-12-15T23:47:21.722658+00:00 |
| Output records | 8,863,209,293 | +0 | 2026-12-15T23:47:21.722658+00:00 |
| Accounted Parquet bytes | 84.73 GiB | +0.00 GiB | 2026-12-15T23:47:21.722658+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-15T23:47:21.722658+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:47:21.722658+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:52:15.801101+00:00 |
| Active repair agents | 1 | -2 | 2026-12-15T23:52:15.826899+00:00 |
| Returned repairs | 3 | +3 | 2026-12-15T23:52:15.826899+00:00 |
| Primary free space | 63.51 GiB | +0.04 GiB | 2026-12-15T23:52:15.800976+00:00 |
| Data-volume free space | 1.31 GiB | -1.56 GiB | 2026-12-15T23:52:15.800976+00:00 |
| Run charges | $43.0054 | +$1.3170 | 2026-12-15T23:52:15.808805+00:00 |
| Project charges | $101.5358 | +$1.3170 | 2026-12-15T23:52:15.808805+00:00 |
| Pending reservations | $0.6634 | -$0.3383 | 2026-12-15T23:52:15.808805+00:00 |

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
