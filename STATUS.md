# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T21:21:54.814519+00:00

**File processing:** ~99.09% (34664/34984); measured 2026-12-16T21:18:05.156183+00:00.

**Workers:** 1 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Latest conversion request** (2026-12-16T21:18:05.576422+00:00) · running · 37 selected IDs

**Repair mode:** Solve blockers; **12 pending fixes** (switch at 15, resume at 5). Active workers: 1 conversion, 1 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b at 2026-12-16T21:16:55.443322+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 1ed861cb1a001f8c9f83c0e8101b3b2069a9d65bc5529786fa1f7d1e4d8efe3b.

**Activity:** Converting eligible retained census tables across source families

**Issue:** None reported

**Budget:** $115.20 / $130 run; $173.73 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 550, 'open': 67}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T21:16:54.959475+00:00 (299.9s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,664 | +0 | 2026-12-16T21:18:05.156183+00:00 |
| Pending source files | 115 | +0 | 2026-12-16T21:18:05.156183+00:00 |
| Partial source files | 28 | +0 | 2026-12-16T21:18:05.156183+00:00 |
| Blocked source files | 177 | +0 | 2026-12-16T21:18:05.156183+00:00 |
| File coverage | 99.09% | +0.0000 pp | 2026-12-16T21:18:05.156183+00:00 |
| Validated batch tables | 101,642 | +36 | 2026-12-16T21:21:51.223309+00:00 |
| Output records | 9,405,020,071 | +10,269,972 | 2026-12-16T21:21:51.223309+00:00 |
| Accounted Parquet bytes | 119.68 GiB | +1.62 GiB | 2026-12-16T21:21:51.223309+00:00 |
| Failed batch tables | 441 | -37 | 2026-12-16T21:21:51.223309+00:00 |
| Held batch tables | 33 | +0 | 2026-12-16T21:21:51.223309+00:00 |
| Active conversion workers | 1 | +1 | 2026-12-16T21:21:51.223309+00:00 |
| Active repair agents | 1 | +1 | 2026-12-16T21:21:55.051473+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T21:21:55.051473+00:00 |
| Primary free space | 14.74 GiB | -1.66 GiB | 2026-12-16T21:21:54.814519+00:00 |
| Data-volume free space | 5.57 GiB | -0.00 GiB | 2026-12-16T21:21:54.814519+00:00 |
| Run charges | $115.1965 | +$1.6037 | 2026-12-16T21:21:54.829632+00:00 |
| Project charges | $173.7270 | +$1.6037 | 2026-12-16T21:21:54.829632+00:00 |
| Pending reservations | $0.7637 | +$0.4345 | 2026-12-16T21:21:54.829632+00:00 |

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
