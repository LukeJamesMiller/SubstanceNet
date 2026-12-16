# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T07:47:12.625755+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T07:43:19.410332+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **20 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565 at 2026-12-16T07:46:53.374003+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 861959d5da015cb94262e47fadc25ef7f1b02f9ee7fce67bc672cbd358ddc565.

**Activity:** Review crosswalk and 64-ID receipt; batch additional eligible failures and refresh companion after production settles.

**Issue:** None reported

**Budget:** $78.36 / $100 run; $136.89 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 128, 'open': 483}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T07:42:12.132720+00:00 (300.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | +0 | 2026-12-16T07:43:19.410332+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T07:43:19.410332+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T07:43:19.410332+00:00 |
| Blocked source files | 198 | +0 | 2026-12-16T07:43:19.410332+00:00 |
| File coverage | 99.03% | +0.0000 pp | 2026-12-16T07:43:19.410332+00:00 |
| Validated batch tables | 101,160 | +12 | 2026-12-16T07:43:17.320035+00:00 |
| Output records | 9,283,967,520 | +3,416,652 | 2026-12-16T07:43:17.320035+00:00 |
| Accounted Parquet bytes | 103.63 GiB | +0.59 GiB | 2026-12-16T07:43:17.320035+00:00 |
| Failed batch tables | 931 | -4 | 2026-12-16T07:43:17.320035+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T07:43:17.320035+00:00 |
| Active conversion workers | 0 | -8 | 2026-12-16T07:47:12.625869+00:00 |
| Active repair agents | 1 | +0 | 2026-12-16T07:47:12.784913+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T07:47:12.784913+00:00 |
| Primary free space | 26.94 GiB | -0.50 GiB | 2026-12-16T07:47:12.625755+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T07:47:12.625755+00:00 |
| Run charges | $78.3582 | +$0.6420 | 2026-12-16T07:47:12.638540+00:00 |
| Project charges | $136.8887 | +$0.6420 | 2026-12-16T07:47:12.638540+00:00 |
| Pending reservations | $0.3659 | -$0.0678 | 2026-12-16T07:47:12.638540+00:00 |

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
