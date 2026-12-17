# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-17T00:07:53.793630+00:00

**File processing:** ~99.51% (34814/34984); measured 2026-12-17T00:03:52.919699+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 2 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T00:03:52.972288+00:00) · returned · 2 selected IDs · validated 2, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **9 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 1 integrated, 1 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Integrate the workbook and JSON repairs as they return; admit the large ACS archive only after measured safe placement.

**Issue:** None reported

**Budget:** $171.40 / $180 run; $229.93 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 584, 'open': 41}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T00:02:53.436653+00:00 (300.4s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,814 | +7 | 2026-12-17T00:03:52.919699+00:00 |
| Pending source files | 73 | +0 | 2026-12-17T00:03:52.919699+00:00 |
| Partial source files | 16 | +2 | 2026-12-17T00:03:52.919699+00:00 |
| Blocked source files | 81 | -9 | 2026-12-17T00:03:52.919699+00:00 |
| File coverage | 99.51% | +0.0200 pp | 2026-12-17T00:03:52.919699+00:00 |
| Validated batch tables | 101,824 | +9 | 2026-12-17T00:03:46.491471+00:00 |
| Output records | 9,438,567,587 | +9 | 2026-12-17T00:03:46.491471+00:00 |
| Accounted Parquet bytes | 120.50 GiB | +0.00 GiB | 2026-12-17T00:03:46.491471+00:00 |
| Failed batch tables | 342 | -9 | 2026-12-17T00:03:46.491471+00:00 |
| Held batch tables | 21 | +0 | 2026-12-17T00:03:46.491471+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-17T00:07:53.793910+00:00 |
| Active repair agents | 1 | -1 | 2026-12-17T00:07:53.993993+00:00 |
| Returned repairs | 2 | +1 | 2026-12-17T00:07:53.993993+00:00 |
| Primary free space | 5.40 GiB | -0.08 GiB | 2026-12-17T00:07:53.793630+00:00 |
| Data-volume free space | 5.21 GiB | -0.00 GiB | 2026-12-17T00:07:53.793630+00:00 |
| Run charges | $171.4028 | +$2.7124 | 2026-12-17T00:07:53.811945+00:00 |
| Project charges | $229.9333 | +$2.7124 | 2026-12-17T00:07:53.811945+00:00 |
| Pending reservations | $1.6482 | -$1.2870 | 2026-12-17T00:07:53.811945+00:00 |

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

### Storage intervention — 2026-12-16T20:42:38Z
Production held; 0 conversion workers. Master incomplete (last measured 34664/34984 files); 54-table row-56 receipt remains queued. No new master verification.
Primary: before 239366144 bytes free; released 17365774336 allocated bytes from 34 superseded map indexes. Historical exports and current map retained. Data: before 1901129728 bytes free; released 4084596736 allocated bytes from single-link non-Parquet cache inputs verified against frozen Git blobs. Settled available bytes by filesystem:
Filesystem           Avail
/dev/vda1      17603645440
/dev/sda        5985726464
Locked worktrees, disputed transport, shared blocks and direct Parquet references retained. No transfer between devices. Evidence: local job receipts 22fda398584bfbef898e3f39c2bed7fd and 2664519d2cc00b1b28685b36e74ef70b. Production remains held pending explicit owner release.

[Owner-requested shutdown report](MASTER_SHUTDOWN.md): 34,719/34,984 files complete at 22:08 UTC; private master not verified complete. Production halted by owner direction.
