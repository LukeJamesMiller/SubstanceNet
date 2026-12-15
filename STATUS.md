# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:17:13.330095+00:00

**File processing:** ~96.58% (33993/35196); measured 2026-12-15T23:15:00.617274+00:00.

**Workers:** 8 active / 8 requested. Engineering: 2 active, 0 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $28.12 / $100 run; $86.65 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:12:12.946432+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,993 | +12 | 2026-12-15T23:15:00.617274+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:15:00.617274+00:00 |
| Partial source files | 627 | -11 | 2026-12-15T23:15:00.617274+00:00 |
| Blocked source files | 448 | -18 | 2026-12-15T23:15:00.617274+00:00 |
| File coverage | 96.58% | baseline | 2026-12-15T23:15:00.617274+00:00 |
| Validated batch tables | 96,488 | +970 | 2026-12-15T23:17:12.852115+00:00 |
| Output records | 8,832,992,866 | +970 | 2026-12-15T23:17:12.852115+00:00 |
| Accounted Parquet bytes | 83.68 GiB | +0.01 GiB | 2026-12-15T23:17:12.852115+00:00 |
| Failed batch tables | 534 | +0 | 2026-12-15T23:17:12.852115+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:17:12.852115+00:00 |
| Active conversion workers | 8 | +8 | 2026-12-15T23:17:12.852115+00:00 |
| Active repair agents | 2 | +0 | 2026-12-15T23:17:13.348319+00:00 |
| Returned repairs | 0 | -1 | 2026-12-15T23:17:13.348319+00:00 |
| Primary free space | 66.31 GiB | -0.03 GiB | 2026-12-15T23:17:13.330095+00:00 |
| Data-volume free space | 7.43 GiB | -0.78 GiB | 2026-12-15T23:17:13.330095+00:00 |
| Run charges | $28.1156 | +$2.0689 | 2026-12-15T23:17:13.336598+00:00 |
| Project charges | $86.6461 | +$2.0689 | 2026-12-15T23:17:13.336598+00:00 |
| Pending reservations | $1.1301 | +$0.6802 | 2026-12-15T23:17:13.336598+00:00 |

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
