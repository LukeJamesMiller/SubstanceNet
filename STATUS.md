# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T08:07:14.724834+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T08:02:17.630758+00:00.

**Workers:** 6 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **18 pending fixes** (switch at 15, resume at 5). Active workers: 6 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565 at 2026-12-16T07:46:53.374003+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $81.91 / $100 run; $140.44 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 246, 'open': 365}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T08:02:14.438446+00:00 (300.3s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T08:02:17.630758+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T08:02:17.630758+00:00 |
| Validated batch tables | 101,282 | +58 | 2026-12-16T08:07:13.867037+00:00 |
| Output records | 9,318,703,482 | +16,513,818 | 2026-12-16T08:07:13.867037+00:00 |
| Accounted Parquet bytes | 108.86 GiB | +2.28 GiB | 2026-12-16T08:07:13.867037+00:00 |
| Failed batch tables | 803 | -56 | 2026-12-16T08:07:13.867037+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T08:07:13.867037+00:00 |
| Active conversion workers | 6 | -2 | 2026-12-16T08:07:13.867037+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T08:07:15.061165+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T08:07:15.061165+00:00 |
| Primary free space | 20.68 GiB | -2.43 GiB | 2026-12-16T08:07:14.724834+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T08:07:14.724834+00:00 |
| Run charges | $81.9108 | +$0.5944 | 2026-12-16T08:07:14.750487+00:00 |
| Project charges | $140.4413 | +$0.5944 | 2026-12-16T08:07:14.750487+00:00 |
| Pending reservations | $0.7939 | +$0.4648 | 2026-12-16T08:07:14.750487+00:00 |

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
