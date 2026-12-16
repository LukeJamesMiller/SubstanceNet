# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** starting | **Observed UTC:** 2026-12-16T07:18:46.806494+00:00

**File processing:** ~99.03% (34643/34984); measured 2026-12-16T05:59:34.687992+00:00.

**Workers:** 0 active / 8 requested. Engineering: deterministic only; 6 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **23 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 8a065d12401754dce985307fc5e220093ea5e53ddec660ea40f68880c4d65a50 at 2026-12-16T05:52:28.443329+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 8a065d12401754dce985307fc5e220093ea5e53ddec660ea40f68880c4d65a50.

**Activity:** starting

**Issue:** None reported

**Budget:** $69.60 / $100 run; $128.13 / $200 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 20, 'open': 586}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T06:00:50.595711+00:00 (4676.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,643 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T05:59:34.687992+00:00 |
| Validated batch tables | 101,060 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Output records | 9,255,495,420 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Accounted Parquet bytes | 99.96 GiB | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Failed batch tables | 1,031 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T05:59:32.857538+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T07:18:46.806647+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T07:18:46.968685+00:00 |
| Returned repairs | 6 | +0 | 2026-12-16T07:18:46.968685+00:00 |
| Primary free space | 31.52 GiB | -0.00 GiB | 2026-12-16T07:18:46.806494+00:00 |
| Data-volume free space | 2.10 GiB | +0.00 GiB | 2026-12-16T07:18:46.806494+00:00 |
| Run charges | $69.5981 | +$0.0000 | 2026-12-16T07:18:46.821193+00:00 |
| Project charges | $128.1286 | +$0.0000 | 2026-12-16T07:18:46.821193+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T07:18:46.821193+00:00 |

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
