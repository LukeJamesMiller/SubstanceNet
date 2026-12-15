# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** waiting_for_work | **Observed UTC:** 2026-12-15T23:22:13.447981+00:00

**File processing:** ~96.58% (33993/35196); measured 2026-12-15T23:22:11.502511+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: waiting_for_work.

**Activity:** Repeat the exact join after terminal receipt, refresh source map, then verify lookup and remaining coverage.

**Issue:** None reported

**Budget:** $31.16 / $100 run; $89.70 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T23:17:13.330095+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,993 | +0 | 2026-12-15T23:22:11.502511+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:22:11.502511+00:00 |
| Partial source files | 631 | +4 | 2026-12-15T23:22:11.502511+00:00 |
| Blocked source files | 444 | -4 | 2026-12-15T23:22:11.502511+00:00 |
| File coverage | 96.58% | +0.0000 pp | 2026-12-15T23:22:11.502511+00:00 |
| Validated batch tables | 98,832 | +2,344 | 2026-12-15T23:22:08.161678+00:00 |
| Output records | 8,832,995,210 | +2,344 | 2026-12-15T23:22:08.161678+00:00 |
| Accounted Parquet bytes | 83.70 GiB | +0.02 GiB | 2026-12-15T23:22:08.161678+00:00 |
| Failed batch tables | 534 | +0 | 2026-12-15T23:22:08.161678+00:00 |
| Held batch tables | 41 | +0 | 2026-12-15T23:22:08.161678+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-15T23:22:13.448263+00:00 |
| Active repair agents | 3 | +1 | 2026-12-15T23:22:13.471783+00:00 |
| Returned repairs | 0 | +0 | 2026-12-15T23:22:13.471783+00:00 |
| Primary free space | 65.92 GiB | -0.38 GiB | 2026-12-15T23:22:13.447981+00:00 |
| Data-volume free space | 7.15 GiB | -0.28 GiB | 2026-12-15T23:22:13.447981+00:00 |
| Run charges | $31.1646 | +$3.0490 | 2026-12-15T23:22:13.455870+00:00 |
| Project charges | $89.6951 | +$3.0490 | 2026-12-15T23:22:13.455870+00:00 |
| Pending reservations | $0.8666 | -$0.2635 | 2026-12-15T23:22:13.455870+00:00 |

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
