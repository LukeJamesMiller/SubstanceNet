# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** starting | **Observed UTC:** 2026-12-15T22:42:10.423358+00:00

**File processing:** ~94.85% (33429/35245); measured 2026-12-15T22:31:49.781329+00:00.

**Workers:** 0 active / 8 requested. Engineering: deterministic only.

**Activity:** Reconcile the current pool's terminal receipt, retry the exact AtlasPlus hold if not already converted, and refresh and verify the source map after writes settle.

**Issue:** None reported

**Budget:** $16.87 / $100 run; $75.40 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:31:50.576195+00:00 (619.8s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,429 | not refreshed | 2026-12-15T22:31:49.781329+00:00 |
| Pending source files | 128 | not refreshed | 2026-12-15T22:31:49.781329+00:00 |
| Partial source files | 709 | not refreshed | 2026-12-15T22:31:49.781329+00:00 |
| Blocked source files | 979 | not refreshed | 2026-12-15T22:31:49.781329+00:00 |
| File coverage | 94.85% | not refreshed | 2026-12-15T22:31:49.781329+00:00 |
| Validated batch tables | 94,543 | not refreshed | 2026-12-15T22:31:46.543344+00:00 |
| Output records | 8,806,662,195 | not refreshed | 2026-12-15T22:31:46.543344+00:00 |
| Accounted Parquet bytes | 83.29 GiB | not refreshed | 2026-12-15T22:31:46.543344+00:00 |
| Failed batch tables | 1,461 | not refreshed | 2026-12-15T22:31:46.543344+00:00 |
| Held batch tables | 89 | not refreshed | 2026-12-15T22:31:46.543344+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T22:42:10.423629+00:00 |
| Active repair agents | 0 | +0 | 2026-12-15T22:42:10.431867+00:00 |
| Returned repairs | 0 | +0 | 2026-12-15T22:42:10.431867+00:00 |
| Primary free space | 72.38 GiB | -0.00 GiB | 2026-12-15T22:42:10.423358+00:00 |
| Data-volume free space | 6.60 GiB | -0.00 GiB | 2026-12-15T22:42:10.423358+00:00 |
| Run charges | $16.8672 | +$0.0000 | 2026-12-15T22:42:10.430298+00:00 |
| Project charges | $75.3977 | +$0.0000 | 2026-12-15T22:42:10.430298+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-15T22:42:10.430298+00:00 |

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
