# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:27:13.648053+00:00

**File processing:** ~96.58% (33993/35196); measured 2026-12-15T23:22:11.502511+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 1 returned; supervisor: working.

**Activity:** Review returned work first; delegate IRS nested XLS repair when capacity allows.

**Issue:** None reported

**Budget:** $33.67 / $100 run; $92.20 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:22:13.447981+00:00 (300.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,993 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Pending source files | 128 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Partial source files | 631 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Blocked source files | 444 | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| File coverage | 96.58% | not refreshed | 2026-12-15T23:22:11.502511+00:00 |
| Validated batch tables | 98,832 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Output records | 8,832,995,210 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Accounted Parquet bytes | 83.70 GiB | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Failed batch tables | 534 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Held batch tables | 41 | not refreshed | 2026-12-15T23:22:08.161678+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:27:13.648167+00:00 |
| Active repair agents | 3 | +0 | 2026-12-15T23:27:13.666160+00:00 |
| Returned repairs | 1 | +1 | 2026-12-15T23:27:13.666160+00:00 |
| Primary free space | 65.83 GiB | -0.09 GiB | 2026-12-15T23:27:13.648053+00:00 |
| Data-volume free space | 6.47 GiB | -0.68 GiB | 2026-12-15T23:27:13.648053+00:00 |
| Run charges | $33.6702 | +$2.5055 | 2026-12-15T23:27:13.654479+00:00 |
| Project charges | $92.2006 | +$2.5055 | 2026-12-15T23:27:13.654479+00:00 |
| Pending reservations | $0.9297 | +$0.0631 | 2026-12-15T23:27:13.654479+00:00 |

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
