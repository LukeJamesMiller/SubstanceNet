# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-15T22:22:04.610194+00:00

**File processing:** ~75.43% (26587/35245); measured 2026-12-15T22:17:09.113072+00:00.

**Workers:** 8 active / 8 requested. Engineering: 0 active, 0 returned.

**Activity:** Converting eligible retained census tables across source families

**Issue:** The private master is readable in a production sample, but the full deliverable is not verified. The coordinated conversion operation is active and the assembler explicitly refuses to refresh the source map while conversion writes are active. AtlasPlus retry completion is not established. Retain the existing map and reconcile the pool's next terminal receipt before refreshing and verifying the companion.

**Budget:** $16.87 / $100 run; $75.40 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:17:03.891627+00:00 (300.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 26,587 | +1,155 | 2026-12-15T22:17:09.113072+00:00 |
| Pending source files | 7,179 | -1,264 | 2026-12-15T22:17:09.113072+00:00 |
| Partial source files | 709 | +27 | 2026-12-15T22:17:09.113072+00:00 |
| Blocked source files | 770 | +82 | 2026-12-15T22:17:09.113072+00:00 |
| File coverage | 75.43% | +3.2771 pp | 2026-12-15T22:17:09.113072+00:00 |
| Validated batch tables | 89,007 | +1,309 | 2026-12-15T22:22:04.359795+00:00 |
| Output records | 7,072,634,957 | +161,964,861 | 2026-12-15T22:22:04.359795+00:00 |
| Accounted Parquet bytes | 73.41 GiB | +2.33 GiB | 2026-12-15T22:22:04.359795+00:00 |
| Failed batch tables | 1,437 | +226 | 2026-12-15T22:22:04.359795+00:00 |
| Held batch tables | 90 | -1 | 2026-12-15T22:22:04.359795+00:00 |
| Active conversion workers | 8 | +0 | 2026-12-15T22:22:04.359795+00:00 |
| Active repair agents | 0 | +0 | 2026-12-15T22:22:04.621817+00:00 |
| Returned repairs | 0 | +0 | 2026-12-15T22:22:04.621817+00:00 |
| Primary free space | 72.88 GiB | -1.50 GiB | 2026-12-15T22:22:04.610194+00:00 |
| Data-volume free space | 7.21 GiB | -1.10 GiB | 2026-12-15T22:22:04.610194+00:00 |
| Run charges | $16.8672 | +$0.0000 | 2026-12-15T22:22:04.620875+00:00 |
| Project charges | $75.3977 | +$0.0000 | 2026-12-15T22:22:04.620875+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-15T22:22:04.620875+00:00 |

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
