# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T04:09:58.738871+00:00

**File processing:** ~98.78% (34568/34996); measured 2026-12-16T04:08:25.231351+00:00.

**Workers:** 0 active / 1 requested. Engineering: 1 active, 0 returned; supervisor: working; 21 retained legacy reports awaiting review.

**Activity:** Confirm the controller's supported reload path and reissue the exact CMS pilot once the patched overlay is loaded.

**Issue:** None reported

**Budget:** $49.33 / $100 run; $107.86 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 2, 'open': 53}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T04:04:57.717980+00:00 (301.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,568 | +2 | 2026-12-16T04:08:25.231351+00:00 |
| Pending source files | 117 | +0 | 2026-12-16T04:08:25.231351+00:00 |
| Partial source files | 100 | -1 | 2026-12-16T04:08:25.231351+00:00 |
| Blocked source files | 211 | -1 | 2026-12-16T04:08:25.231351+00:00 |
| File coverage | 98.78% | +0.0057 pp | 2026-12-16T04:08:25.231351+00:00 |
| Validated batch tables | 101,034 | +26 | 2026-12-16T04:08:23.417080+00:00 |
| Output records | 9,250,366,212 | +7,486,173 | 2026-12-16T04:08:23.417080+00:00 |
| Accounted Parquet bytes | 99.79 GiB | +0.54 GiB | 2026-12-16T04:08:23.417080+00:00 |
| Failed batch tables | 499 | -1 | 2026-12-16T04:08:23.417080+00:00 |
| Held batch tables | 41 | +0 | 2026-12-16T04:08:23.417080+00:00 |
| Active conversion workers | 0 | -1 | 2026-12-16T04:09:58.738981+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T04:09:58.862743+00:00 |
| Returned repairs | 21 | +0 | 2026-12-16T04:09:58.862743+00:00 |
| Primary free space | 45.47 GiB | -0.51 GiB | 2026-12-16T04:09:58.738871+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T04:09:58.738871+00:00 |
| Run charges | $49.3339 | +$0.6045 | 2026-12-16T04:09:58.747706+00:00 |
| Project charges | $107.8643 | +$0.6045 | 2026-12-16T04:09:58.747706+00:00 |
| Pending reservations | $0.4136 | +$0.4136 | 2026-12-16T04:09:58.747706+00:00 |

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
