# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** waiting_for_owner | **Observed UTC:** 2026-12-16T20:07:08.818433+00:00

**File processing:** ~99.09% (34664/34984); measured 2026-12-16T19:17:58.375813+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: waiting_for_owner (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Repair mode:** Solve blockers; **12 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 0 integrated, 0 validated.

**Repair policy:** read directions revision 540a340d1d58e392e5c44e39f463294c863179cde2d0cf42bab5d6cca1ecebb3 at 2026-12-16T19:47:08.066303+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** Q-060 requests an orderly offline maintenance window or independent primary working space. Both service locks are held. The reviewed Git-recoverable worktree subset represents 1.34 GiB; zero bytes were released. Primary free space was 241,025,024 bytes, below the 512 MiB row-56 threshold. No conversion workers are active. Preserve and resume the exact 54-table intent after checking actual headroom. The private checkpoint remains incomplete: 34,664/34,984 files complete and 708 missing native locators..

**Controller:** next-04.3-native-recovery; owner direction read: 540a340d1d58e392e5c44e39f463294c863179cde2d0cf42bab5d6cca1ecebb3.

**Activity:** Resume exact queued row-56 receipt after authorized maintenance and peak-space check.

**Issue:** Q-060 requests an orderly offline maintenance window or independent primary working space. Both service locks are held. The reviewed Git-recoverable worktree subset represents 1.34 GiB; zero bytes were released. Primary free space was 241,025,024 bytes, below the 512 MiB row-56 threshold. No conversion workers are active. Preserve and resume the exact 54-table intent after checking actual headroom. The private checkpoint remains incomplete: 34,664/34,984 files complete and 708 missing native locators.

**Budget:** $111.31 / $130 run; $169.84 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 520, 'open': 97}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T20:02:08.196588+00:00 (300.6s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,664 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Blocked source files | 177 | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| File coverage | 99.09% | not refreshed | 2026-12-16T19:17:58.375813+00:00 |
| Validated batch tables | 101,606 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Output records | 9,394,750,099 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Accounted Parquet bytes | 118.06 GiB | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Failed batch tables | 478 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T20:07:08.818612+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T20:07:08.991910+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T20:07:08.991910+00:00 |
| Primary free space | 0.22 GiB | -0.00 GiB | 2026-12-16T20:07:08.818433+00:00 |
| Data-volume free space | 1.77 GiB | +0.00 GiB | 2026-12-16T20:07:08.818433+00:00 |
| Run charges | $111.3071 | +$0.0000 | 2026-12-16T20:07:08.832910+00:00 |
| Project charges | $169.8376 | +$0.0000 | 2026-12-16T20:07:08.832910+00:00 |
| Pending reservations | $0.3291 | +$0.0000 | 2026-12-16T20:07:08.832910+00:00 |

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
