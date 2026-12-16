# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T19:17:14.432709+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T18:42:39.036793+00:00.

**Workers:** 0 active / 8 requested. Engineering: 1 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 2 retained legacy reports awaiting review.

**Repair mode:** Solve blockers; **11 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 1 repair.

**Fixes since previous report:** 4 integrated, 0 validated.

**Repair policy:** read directions revision 79494614d896e1bc4806a38a2e4ad9c733377389aabe20b84200afa30dddffdc at 2026-12-16T19:07:15.641500+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T17:43:46.265159+00:00.

**Constraints:** None reported.

**Controller:** next-04.3-native-recovery; owner direction read: 79494614d896e1bc4806a38a2e4ad9c733377389aabe20b84200afa30dddffdc.

**Activity:** Inspect retained row-42 integration progress and evaluate returned transport safeguards before reclamation.

**Issue:** None reported

**Budget:** $105.32 / $130 run; $163.86 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 520, 'open': 96}; queued conversions: 1.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T19:12:14.361576+00:00 (300.1s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T18:42:39.036793+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T18:42:39.036793+00:00 |
| Partial source files | 28 | not refreshed | 2026-12-16T18:42:39.036793+00:00 |
| Blocked source files | 197 | not refreshed | 2026-12-16T18:42:39.036793+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T18:42:39.036793+00:00 |
| Validated batch tables | 101,606 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Output records | 9,394,750,099 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Accounted Parquet bytes | 118.06 GiB | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Failed batch tables | 478 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T18:42:37.230848+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T19:17:14.432891+00:00 |
| Active repair agents | 1 | -1 | 2026-12-16T19:17:14.587329+00:00 |
| Returned repairs | 2 | +0 | 2026-12-16T19:17:14.587329+00:00 |
| Primary free space | 0.78 GiB | -0.26 GiB | 2026-12-16T19:17:14.432709+00:00 |
| Data-volume free space | 1.77 GiB | -0.00 GiB | 2026-12-16T19:17:14.432709+00:00 |
| Run charges | $105.3246 | +$1.4017 | 2026-12-16T19:17:14.448527+00:00 |
| Project charges | $163.8551 | +$1.4017 | 2026-12-16T19:17:14.448527+00:00 |
| Pending reservations | $0.8035 | -$0.0237 | 2026-12-16T19:17:14.448527+00:00 |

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
