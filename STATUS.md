# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-16T05:35:31.695412+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:31:54.674541+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 1 returned; supervisor: blocked; 6 retained legacy reports awaiting review.

**Activity:** Use the parent controller's supported same-run reload boundary; retain existing accounting, worklist and scoped ACS retry history.

**Issue:** Q-055 remains unresolved: the staged repair-admission policy requires a supported parent-controller same-run reload, which is not available through the managed tools. The verified private checkpoint remains incomplete with 1,275 required locator gaps and no active workers at verification. Preserve the existing accounting, worklist and retry history on reload.

**Budget:** $67.31 / $100 run; $125.84 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 19, 'deferred': 1, 'open': 586}; queued conversions: 0.

Deferred P-3ebfcec8f1ca: Q-056 (5/5 failed attempts).

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T05:33:47.045093+00:00 (104.7s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | not refreshed | 2026-12-16T05:31:54.674541+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T05:31:54.674541+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T05:31:54.674541+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T05:31:54.674541+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T05:31:54.674541+00:00 |
| Validated batch tables | 101,059 | not refreshed | 2026-12-16T05:31:52.550378+00:00 |
| Output records | 9,255,210,699 | not refreshed | 2026-12-16T05:31:52.550378+00:00 |
| Accounted Parquet bytes | 99.96 GiB | not refreshed | 2026-12-16T05:31:52.550378+00:00 |
| Failed batch tables | 1,032 | not refreshed | 2026-12-16T05:31:52.550378+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T05:31:52.550378+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T05:35:31.695706+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T05:35:31.843523+00:00 |
| Returned repairs | 7 | +0 | 2026-12-16T05:35:31.843523+00:00 |
| Primary free space | 8.35 GiB | -0.00 GiB | 2026-12-16T05:35:31.695412+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T05:35:31.695412+00:00 |
| Run charges | $67.3135 | +$0.3145 | 2026-12-16T05:35:31.706250+00:00 |
| Project charges | $125.8440 | +$0.3145 | 2026-12-16T05:35:31.706250+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T05:35:31.706250+00:00 |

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
