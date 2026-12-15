# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:12:12.946432+00:00

**File processing:** ~96.5% (33981/35213); measured 2026-12-15T23:09:30.415933+00:00.

**Workers:** 0 active / 8 requested. Engineering: 2 active, 1 returned; supervisor: working.

**Activity:** Integrate returned exact repairs, run scoped production conversions, and reverify.

**Issue:** None reported

**Budget:** $26.05 / $100 run; $84.58 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:07:12.904333+00:00 (300.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,981 | +65 | 2026-12-15T23:09:30.415933+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:09:30.415933+00:00 |
| Partial source files | 638 | -65 | 2026-12-15T23:09:30.415933+00:00 |
| Blocked source files | 466 | +0 | 2026-12-15T23:09:30.415933+00:00 |
| File coverage | 96.50% | +0.1846 pp | 2026-12-15T23:09:30.415933+00:00 |
| Validated batch tables | 95,518 | +128 | 2026-12-15T23:09:28.555495+00:00 |
| Output records | 8,832,991,896 | +2,560 | 2026-12-15T23:09:28.555495+00:00 |
| Accounted Parquet bytes | 83.67 GiB | +0.00 GiB | 2026-12-15T23:09:28.555495+00:00 |
| Failed batch tables | 534 | -128 | 2026-12-15T23:09:28.555495+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:09:28.555495+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:12:12.946542+00:00 |
| Active repair agents | 2 | +1 | 2026-12-15T23:12:12.960423+00:00 |
| Returned repairs | 1 | -1 | 2026-12-15T23:12:12.960423+00:00 |
| Primary free space | 66.34 GiB | -0.37 GiB | 2026-12-15T23:12:12.946432+00:00 |
| Data-volume free space | 8.21 GiB | -0.66 GiB | 2026-12-15T23:12:12.946432+00:00 |
| Run charges | $26.0468 | +$1.9554 | 2026-12-15T23:12:12.951917+00:00 |
| Project charges | $84.5772 | +$1.9554 | 2026-12-15T23:12:12.951917+00:00 |
| Pending reservations | $0.4499 | -$0.3213 | 2026-12-15T23:12:12.951917+00:00 |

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
