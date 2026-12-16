# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:50:11.488275+00:00

**File processing:** ~98.99% (34643/34996); measured 2026-12-16T04:49:36.312442+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: working; 7 retained legacy reports awaiting review.

**Activity:** Inspect queued retry receipts and read back real output plus nested source traces before broad recovery.

**Issue:** None reported

**Budget:** $57.04 / $100 run; $115.57 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 4, 'open': 601}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:45:11.132749+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T04:49:36.312442+00:00 |
| Pending source files | 115 | -2 | 2026-12-16T04:49:36.312442+00:00 |
| Partial source files | 27 | +1 | 2026-12-16T04:49:36.312442+00:00 |
| Blocked source files | 211 | +1 | 2026-12-16T04:49:36.312442+00:00 |
| File coverage | 98.99% | +0.0000 pp | 2026-12-16T04:49:36.312442+00:00 |
| Validated batch tables | 101,044 | +2 | 2026-12-16T04:49:34.184320+00:00 |
| Output records | 9,250,939,884 | +570,554 | 2026-12-16T04:49:34.184320+00:00 |
| Accounted Parquet bytes | 99.85 GiB | +0.07 GiB | 2026-12-16T04:49:34.184320+00:00 |
| Failed batch tables | 1,047 | +548 | 2026-12-16T04:49:34.184320+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T04:49:34.184320+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-16T04:50:11.488464+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T04:50:11.641670+00:00 |
| Returned repairs | 8 | +0 | 2026-12-16T04:50:11.641670+00:00 |
| Primary free space | 15.46 GiB | -15.04 GiB | 2026-12-16T04:50:11.488275+00:00 |
| Data-volume free space | 2.10 GiB | -0.00 GiB | 2026-12-16T04:50:11.488275+00:00 |
| Run charges | $57.0404 | +$0.5845 | 2026-12-16T04:50:11.499785+00:00 |
| Project charges | $115.5708 | +$0.5845 | 2026-12-16T04:50:11.499785+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T04:50:11.499785+00:00 |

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
