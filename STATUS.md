# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-15T23:02:12.739092+00:00

**File processing:** ~96.3% (33910/35213); measured 2026-12-15T23:01:35.199186+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 2 returned; supervisor: working.

**Activity:** Check HUD pilot terminal receipt and submit remaining exact IDs; prepare guarded LEHD journal relink after coordinator is idle. FCC and LEHD source-map engineering delegated.

**Issue:** None reported

**Budget:** $22.02 / $100 run; $80.55 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-15T22:57:12.702492+00:00 (300.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 33,910 | +0 | 2026-12-15T23:01:35.199186+00:00 |
| Pending source files | 128 | +0 | 2026-12-15T23:01:35.199186+00:00 |
| Partial source files | 709 | +0 | 2026-12-15T23:01:35.199186+00:00 |
| Blocked source files | 466 | -32 | 2026-12-15T23:01:35.199186+00:00 |
| File coverage | 96.30% | baseline | 2026-12-15T23:01:35.199186+00:00 |
| Validated batch tables | 95,123 | +3 | 2026-12-15T23:01:31.992627+00:00 |
| Output records | 8,806,719,160 | +9,660 | 2026-12-15T23:01:31.992627+00:00 |
| Accounted Parquet bytes | 83.30 GiB | +0.00 GiB | 2026-12-15T23:01:31.992627+00:00 |
| Failed batch tables | 881 | -3 | 2026-12-15T23:01:31.992627+00:00 |
| Held batch tables | 89 | +0 | 2026-12-15T23:01:31.992627+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-15T23:02:12.739229+00:00 |
| Active repair agents | 3 | +0 | 2026-12-15T23:02:12.751502+00:00 |
| Returned repairs | 2 | +2 | 2026-12-15T23:02:12.751502+00:00 |
| Primary free space | 66.72 GiB | -0.03 GiB | 2026-12-15T23:02:12.739092+00:00 |
| Data-volume free space | 10.14 GiB | -0.66 GiB | 2026-12-15T23:02:12.739092+00:00 |
| Run charges | $22.0230 | +$2.3077 | 2026-12-15T23:02:12.744765+00:00 |
| Project charges | $80.5535 | +$2.3077 | 2026-12-15T23:02:12.744765+00:00 |
| Pending reservations | $1.6968 | -$0.4199 | 2026-12-15T23:02:12.744765+00:00 |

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
