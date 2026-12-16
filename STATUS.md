# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T22:13:40.702053+00:00

**File processing:** ~99.24% (34719/34984); measured 2026-12-16T22:08:50.103971+00:00.

**Workers:** 0 active / 8 requested. Engineering: 3 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol.

**Latest conversion request** (2026-12-16T22:08:50.137373+00:00) · returned · dispatcher selection  · validated 20, failed 0, held 0, interrupted 0

**Repair mode:** Solve blockers; **12 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 3 repair.

**Fixes since previous report:** 1 integrated, 0 validated.

**Repair policy:** read directions revision f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264 at 2026-12-16T21:43:56.840249+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: f69ec8472aaf0db41831bbf962b0ac872f2b08f40640aaabcd5e56f1589e4264.

**Activity:** Review the ACS and row-37 reader returns and run eligible original tasks.

**Issue:** None reported

**Budget:** $142.00 / $180 run; $200.53 / $250 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 572, 'open': 50}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T22:08:40.588338+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,719 | +0 | 2026-12-16T22:08:50.103971+00:00 |
| Pending source files | 83 | -20 | 2026-12-16T22:08:50.103971+00:00 |
| Partial source files | 42 | +20 | 2026-12-16T22:08:50.103971+00:00 |
| Blocked source files | 140 | +0 | 2026-12-16T22:08:50.103971+00:00 |
| File coverage | 99.24% | +0.0000 pp | 2026-12-16T22:08:50.103971+00:00 |
| Validated batch tables | 101,747 | +2 | 2026-12-16T22:08:47.730605+00:00 |
| Output records | 9,429,711,068 | +4,251,494 | 2026-12-16T22:08:47.730605+00:00 |
| Accounted Parquet bytes | 120.41 GiB | +0.05 GiB | 2026-12-16T22:08:47.730605+00:00 |
| Failed batch tables | 397 | +0 | 2026-12-16T22:08:47.730605+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T22:08:47.730605+00:00 |
| Active conversion workers | 0 | -2 | 2026-12-16T22:13:40.702247+00:00 |
| Active repair agents | 3 | +0 | 2026-12-16T22:13:41.068420+00:00 |
| Returned repairs | 0 | +0 | 2026-12-16T22:13:41.068420+00:00 |
| Primary free space | 9.57 GiB | -0.81 GiB | 2026-12-16T22:13:40.702053+00:00 |
| Data-volume free space | 5.57 GiB | +0.00 GiB | 2026-12-16T22:13:40.702053+00:00 |
| Run charges | $141.9990 | +$4.8490 | 2026-12-16T22:13:40.742607+00:00 |
| Project charges | $200.5295 | +$4.8490 | 2026-12-16T22:13:40.742607+00:00 |
| Pending reservations | $0.7923 | -$0.4756 | 2026-12-16T22:13:40.742607+00:00 |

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
