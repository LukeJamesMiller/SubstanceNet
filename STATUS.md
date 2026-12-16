# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:19:59.933873+00:00

**File processing:** ~98.79% (34573/34996); measured 2026-12-16T04:18:48.567356+00:00.

**Workers:** 0 active / 1 requested. Engineering: 0 active, 0 returned; supervisor: working; 18 retained legacy reports awaiting review.

**Activity:** Inspect canonical receipt, then scope the three held siblings separately; verify refreshed source lookup after conversion.

**Issue:** None reported

**Budget:** $50.77 / $100 run; $109.30 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 3, 'open': 52}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:14:59.210170+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,573 | +5 | 2026-12-16T04:18:48.567356+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T04:18:48.567356+00:00 |
| Partial source files | 96 | -4 | 2026-12-16T04:18:48.567356+00:00 |
| Blocked source files | 210 | -1 | 2026-12-16T04:18:48.567356+00:00 |
| File coverage | 98.79% | +0.0143 pp | 2026-12-16T04:18:48.567356+00:00 |
| Validated batch tables | 101,042 | +8 | 2026-12-16T04:18:46.696086+00:00 |
| Output records | 9,250,369,330 | +3,118 | 2026-12-16T04:18:46.696086+00:00 |
| Accounted Parquet bytes | 99.79 GiB | +0.00 GiB | 2026-12-16T04:18:46.696086+00:00 |
| Failed batch tables | 499 | -5 | 2026-12-16T04:18:46.696086+00:00 |
| Held batch tables | 33 | -3 | 2026-12-16T04:18:46.696086+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T04:19:59.933978+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T04:20:00.136078+00:00 |
| Returned repairs | 18 | -2 | 2026-12-16T04:20:00.136078+00:00 |
| Primary free space | 43.10 GiB | -1.58 GiB | 2026-12-16T04:19:59.933873+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T04:19:59.933873+00:00 |
| Run charges | $50.7680 | +$0.3855 | 2026-12-16T04:19:59.993657+00:00 |
| Project charges | $109.2985 | +$0.3855 | 2026-12-16T04:19:59.993657+00:00 |
| Pending reservations | $0.0000 | -$0.4106 | 2026-12-16T04:19:59.993657+00:00 |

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
