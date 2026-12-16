# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T00:07:18.212634+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T00:02:23.349194+00:00.

**Workers:** 8 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: waiting_for_work.

**Activity:** Converting eligible retained census tables across source families

**Issue:** ValueError: substancenet_master_parallel.py: deterministic engine changed; review this compatibility edit:             active_disk_reservation = sum(entry["chunk"]["disk_bytes"] for entry in active) + sum(sh

**Budget:** $45.96 / $100 run; $104.49 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T00:02:17.157440+00:00 (301.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | +113 | 2026-12-16T00:02:23.349194+00:00 |
| Pending source files | 118 | +0 | 2026-12-16T00:02:23.349194+00:00 |
| Partial source files | 101 | -113 | 2026-12-16T00:02:23.349194+00:00 |
| Blocked source files | 212 | -14 | 2026-12-16T00:02:23.349194+00:00 |
| File coverage | 98.77% | baseline | 2026-12-16T00:02:23.349194+00:00 |
| Validated batch tables | 100,162 | +189 | 2026-12-16T00:07:17.311896+00:00 |
| Output records | 8,957,709,561 | +54,530,771 | 2026-12-16T00:07:17.311896+00:00 |
| Accounted Parquet bytes | 88.78 GiB | +2.26 GiB | 2026-12-16T00:07:17.311896+00:00 |
| Failed batch tables | 500 | +0 | 2026-12-16T00:07:17.311896+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T00:07:17.311896+00:00 |
| Active conversion workers | 8 | +0 | 2026-12-16T00:07:17.311896+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T00:07:18.308448+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T00:07:18.308448+00:00 |
| Primary free space | 53.73 GiB | -0.02 GiB | 2026-12-16T00:07:18.212634+00:00 |
| Data-volume free space | 5.85 GiB | -2.44 GiB | 2026-12-16T00:07:18.212634+00:00 |
| Run charges | $45.9610 | +$0.0091 | 2026-12-16T00:07:18.249643+00:00 |
| Project charges | $104.4914 | +$0.0091 | 2026-12-16T00:07:18.249643+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T00:07:18.249643+00:00 |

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
