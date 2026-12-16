# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** running | **Observed UTC:** 2026-12-16T08:39:42.267037+00:00

**File processing:** ~99.03% (34644/34984); measured 2026-12-16T08:32:17.181935+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: working (gpt-6.2-astra, effort low); ordinary engineering: gpt-6.2-sol; 3 retained legacy reports awaiting review.

**Repair mode:** Implement fixes; **14 pending fixes** (switch at 15, resume at 5). Active workers: 0 conversion, 0 repair.

**Fixes since previous report:** 1 integrated, 6 validated.

**Repair policy:** read directions revision 8511be3005408150aae78b9a3aff0ec05dd468bacdf5b86740bcd9826dd894d6 at 2026-12-16T08:16:11.046490+00:00; first enforced 2026-12-16T05:38:03.964259+00:00; last transition 2026-12-16T05:38:03.964256+00:00.

**Constraints:** New independent repair investigations not admitted; targeted follow-up and conversion remain eligible.

**Controller:** next-04.2-native-recovery; owner direction read: 8511be3005408150aae78b9a3aff0ec05dd468bacdf5b86740bcd9826dd894d6.

**Activity:** Check exact cohort outcomes, continue eligible ACS batches, review adjudication patch and refresh companion at idle boundary.

**Issue:** None reported

**Budget:** $84.08 / $100 run; $142.61 / $200 project.

**Unresolved request exposure:** $0.33.

**Engineering problems:** {'resolved': 278, 'open': 334}; queued conversions: 0.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T08:34:42.062552+00:00 (300.2s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,644 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Pending source files | 115 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Partial source files | 27 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Blocked source files | 198 | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| File coverage | 99.03% | not refreshed | 2026-12-16T08:32:17.181935+00:00 |
| Validated batch tables | 101,310 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Output records | 9,326,675,670 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Accounted Parquet bytes | 109.89 GiB | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Failed batch tables | 781 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Held batch tables | 33 | not refreshed | 2026-12-16T08:32:14.147507+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T08:39:42.267243+00:00 |
| Active repair agents | 0 | -1 | 2026-12-16T08:39:42.411421+00:00 |
| Returned repairs | 3 | +0 | 2026-12-16T08:39:42.411421+00:00 |
| Primary free space | 19.28 GiB | -0.48 GiB | 2026-12-16T08:39:42.267037+00:00 |
| Data-volume free space | 2.09 GiB | -0.00 GiB | 2026-12-16T08:39:42.267037+00:00 |
| Run charges | $84.0765 | +$0.9768 | 2026-12-16T08:39:42.280568+00:00 |
| Project charges | $142.6070 | +$0.9768 | 2026-12-16T08:39:42.280568+00:00 |
| Pending reservations | $0.3291 | -$0.4702 | 2026-12-16T08:39:42.280568+00:00 |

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
