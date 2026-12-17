# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** budget_blocked | **Observed UTC:** 2026-12-17T00:34:32.392901+00:00

**File processing:** ~99.67% (34870/34984); measured 2026-12-17T00:22:25.154740+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: budget_blocked (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-17T00:22:25.191109+00:00) · returned · 14 selected IDs · validated 0, failed 14, held 0, interrupted 0

**Repair mode:** Solve blockers; **8 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5 at 2026-12-16T23:37:56.418359+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** BudgetExceeded: Request reservation $0.447360 exceeds the remaining allowance $0.353919..

**Controller:** next-04.3-native-recovery; owner direction read: 40c77687c15fa27cc295caf87248fb2bbf396018dfb15440f50ba1733ec5f6a5.

**Activity:** Apply the installed metadata reader to other matching JSON failures, then review ACS access work.

**Issue:** BudgetExceeded: Request reservation $0.447360 exceeds the remaining allowance $0.353919.

**Budget:** $179.32 / $180 run; $237.85 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 591, 'open': 35}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-17T00:29:32.407989+00:00 (300.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,870 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Pending source files | 73 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Partial source files | 5 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Blocked source files | 36 | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| File coverage | 99.67% | not refreshed | 2026-12-17T00:22:25.154740+00:00 |
| Validated batch tables | 101,885 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Output records | 9,438,568,265 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Accounted Parquet bytes | 120.53 GiB | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Failed batch tables | 281 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Held batch tables | 21 | not refreshed | 2026-12-17T00:22:22.774477+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-17T00:34:32.393100+00:00 |
| Active repair agents | 0 | +0 | 2026-12-17T00:34:32.590191+00:00 |
| Returned repairs | 0 | +0 | 2026-12-17T00:34:32.590191+00:00 |
| Primary free space | 2.79 GiB | -0.00 GiB | 2026-12-17T00:34:32.392901+00:00 |
| Data-volume free space | 4.97 GiB | +0.00 GiB | 2026-12-17T00:34:32.392901+00:00 |
| Run charges | $179.3170 | +$0.0000 | 2026-12-17T00:34:32.411683+00:00 |
| Project charges | $237.8474 | +$0.0000 | 2026-12-17T00:34:32.411683+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-17T00:34:32.411683+00:00 |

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
