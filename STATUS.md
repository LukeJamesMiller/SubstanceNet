# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-18T20:04:25.890134+00:00

**File processing:** ~99.88% (34942/34984); measured 2026-12-18T19:59:28.680417+00:00.

**Workers:** 5 active / 8 requested. Engineering: deterministic only.

**Latest conversion request** (2026-12-18T19:54:22.627428+00:00) · running · dispatcher selection 

**Repair mode:** Solve blockers; **6 pending fixes** (switch at 15, resume at 5). Active workers: 5 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3 at 2026-12-17T01:26:02.055791+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Resource admission: memory headroom 1474297856 bytes, next minimum 319098880; output headroom 364556516 bytes, next minimum 390420334; cache headroom 364556516 bytes, next minimum 0; journal filesystem headroom 1679347712 bytes.

**Controller:** next-04.3-native-recovery; owner direction read: 907294baab43b3ce658cbe493af1ea462a0fb070f94747113dcb86a994677aa3.

**Activity:** Converting and spot-checking for row-47-acs-2016-flat-sequence | 76/196 validated | 26 pilots, 16 spot checks, 0 mismatches this run

**Issue:** Resource admission: memory headroom 1474297856 bytes, next minimum 319098880; output headroom 364556516 bytes, next minimum 390420334; cache headroom 364556516 bytes, next minimum 0; journal filesystem headroom 1679347712 bytes

**Budget:** $205.82 / $210 run; $264.35 / $270 project.

**Unresolved request exposure:** $0.00.

**Engineering problems:** {'resolved': 624, 'open': 28}; queued conversions: 0.

**Final assembly:** prepared; completion uses conversion receipts and the row-to-source map.

## Advancement since previous report

Since 2026-12-18T19:59:22.865494+00:00 (303.0s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,942 | +45 | 2026-12-18T19:59:28.680417+00:00 |
| Pending source files | 26 | -46 | 2026-12-18T19:59:28.680417+00:00 |
| Partial source files | 4 | +1 | 2026-12-18T19:59:28.680417+00:00 |
| Blocked source files | 12 | +0 | 2026-12-18T19:59:28.680417+00:00 |
| File coverage | 99.88% | +0.1286 pp | 2026-12-18T19:59:28.680417+00:00 |
| Validated batch tables | 102,111 | +39 | 2026-12-18T20:04:25.391211+00:00 |
| Output records | 9,479,098,092 | +11,103,768 | 2026-12-18T20:04:25.391211+00:00 |
| Accounted Parquet bytes | 126.63 GiB | +2.69 GiB | 2026-12-18T20:04:25.391211+00:00 |
| Failed batch tables | 250 | +0 | 2026-12-18T20:04:25.391211+00:00 |
| Held batch tables | 20 | +0 | 2026-12-18T20:04:25.391211+00:00 |
| Active conversion workers | 5 | -3 | 2026-12-18T20:04:25.391211+00:00 |
| Active repair agents | 0 | +0 | 2026-12-18T20:04:26.250115+00:00 |
| Returned repairs | 0 | +0 | 2026-12-18T20:04:26.250115+00:00 |
| Primary free space | 2.60 GiB | -2.58 GiB | 2026-12-18T20:04:25.890134+00:00 |
| Data-volume free space | 2.06 GiB | -0.00 GiB | 2026-12-18T20:04:25.890134+00:00 |
| Run charges | $205.8234 | +$0.0000 | 2026-12-18T20:04:25.936776+00:00 |
| Project charges | $264.3539 | +$0.0000 | 2026-12-18T20:04:25.936776+00:00 |
| Pending reservations | $2.7128 | +$0.0000 | 2026-12-18T20:04:25.936776+00:00 |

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
