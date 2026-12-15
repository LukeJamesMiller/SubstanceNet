# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:07:12.904333+00:00

**File processing:** ~96.32% (33916/35213); measured 2026-12-15T23:07:04.173745+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: working.

**Activity:** Review the returning LEHD, FCC and HUD JSON repairs; validate the actual unified lookup after integration.

**Issue:** None reported

**Budget:** $24.09 / $100 run; $82.62 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:02:12.739092+00:00 (300.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,916 | +6 | 2026-12-15T23:07:04.173745+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:07:04.173745+00:00 |
| Partial source files | 703 | -6 | 2026-12-15T23:07:04.173745+00:00 |
| Blocked source files | 466 | +0 | 2026-12-15T23:07:04.173745+00:00 |
| File coverage | 96.32% | +0.0170 pp | 2026-12-15T23:07:04.173745+00:00 |
| Validated batch tables | 95,390 | +267 | 2026-12-15T23:07:02.493647+00:00 |
| Output records | 8,832,989,336 | +26,270,176 | 2026-12-15T23:07:02.493647+00:00 |
| Accounted Parquet bytes | 83.67 GiB | +0.37 GiB | 2026-12-15T23:07:02.493647+00:00 |
| Failed batch tables | 662 | -219 | 2026-12-15T23:07:02.493647+00:00 |
| Held batch tables | 41 | -48 | 2026-12-15T23:07:02.493647+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:07:12.904476+00:00 |
| Active repair agents | 1 | -2 | 2026-12-15T23:07:12.917188+00:00 |
| Returned repairs | 2 | +0 | 2026-12-15T23:07:12.917188+00:00 |
| Primary free space | 66.71 GiB | -0.01 GiB | 2026-12-15T23:07:12.904333+00:00 |
| Data-volume free space | 8.87 GiB | -1.27 GiB | 2026-12-15T23:07:12.904333+00:00 |
| Run charges | $24.0914 | +$2.0683 | 2026-12-15T23:07:12.909867+00:00 |
| Project charges | $82.6218 | +$2.0683 | 2026-12-15T23:07:12.909867+00:00 |
| Pending reservations | $0.7712 | -$0.9256 | 2026-12-15T23:07:12.909867+00:00 |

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
