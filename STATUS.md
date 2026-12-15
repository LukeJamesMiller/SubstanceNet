# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:37:14.277599+00:00

**File processing:** ~97.12% (34002/35010); measured 2026-12-15T23:37:02.125672+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: working.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $38.39 / $100 run; $96.92 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:32:13.742088+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,002 | +9 | 2026-12-15T23:37:02.125672+00:00 |
| Pending source files | 118 | -9 | 2026-12-15T23:37:02.125672+00:00 |
| Partial source files | 632 | +0 | 2026-12-15T23:37:02.125672+00:00 |
| Blocked source files | 258 | +0 | 2026-12-15T23:37:02.125672+00:00 |
| File coverage | 97.12% | +0.0257 pp | 2026-12-15T23:37:02.125672+00:00 |
| Validated batch tables | 98,924 | +90 | 2026-12-15T23:37:12.432534+00:00 |
| Output records | 8,853,388,525 | +20,128,270 | 2026-12-15T23:37:12.432534+00:00 |
| Accounted Parquet bytes | 84.06 GiB | +0.35 GiB | 2026-12-15T23:37:12.432534+00:00 |
| Failed batch tables | 534 | +0 | 2026-12-15T23:37:12.432534+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:37:12.432534+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:37:12.432534+00:00 |
| Active repair agents | 1 | -1 | 2026-12-15T23:37:14.309508+00:00 |
| Returned repairs | 2 | +0 | 2026-12-15T23:37:14.309508+00:00 |
| Primary free space | 65.22 GiB | -0.48 GiB | 2026-12-15T23:37:14.277599+00:00 |
| Data-volume free space | 5.27 GiB | -0.52 GiB | 2026-12-15T23:37:14.277599+00:00 |
| Run charges | $38.3851 | +$2.5708 | 2026-12-15T23:37:14.289657+00:00 |
| Project charges | $96.9156 | +$2.5708 | 2026-12-15T23:37:14.289657+00:00 |
| Pending reservations | $0.7864 | +$0.2951 | 2026-12-15T23:37:14.289657+00:00 |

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
