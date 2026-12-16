# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**State:** blocked | **Observed UTC:** 2026-12-16T03:10:50.976250+00:00

**File processing:** ~98.77% (34565/34996); measured 2026-12-16T00:19:15.504359+00:00.

**Workers:** 0 active / 8 requested. Engineering: 0 active, 0 returned; supervisor: blocked.

**Activity:** Confirm the controller's supported reload path and reissue the exact CMS pilot once the patched overlay is loaded.

**Issue:** No change in controller or work revision. The installed compatibility patch needs a supported same-run controller reload preserving the ledger before CMS pilot row-29-table-17b73cbd1f85c470584b1d7a can be admitted. Private checkpoint remains usable with 1,942 required locator gaps.

**Budget:** $47.92 / $100 run; $106.45 / $200 project.

**Final assembly:** prepared; private master verification separate.

## Advancement since previous report

Since 2026-12-16T03:06:56.484825+00:00 (234.5s; previous GitHub report)

| Metric | Current | Change | Measured UTC |
|---|---:|---:|---|
| Completed source files | 34,565 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Pending source files | 118 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Partial source files | 101 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Blocked source files | 212 | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| File coverage | 98.77% | not refreshed | 2026-12-16T00:19:15.504359+00:00 |
| Validated batch tables | 100,492 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Output records | 9,073,219,403 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Accounted Parquet bytes | 94.04 GiB | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Failed batch tables | 500 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Held batch tables | 41 | not refreshed | 2026-12-16T00:19:13.734455+00:00 |
| Active conversion workers | 0 | +0 | 2026-12-16T03:10:50.976349+00:00 |
| Active repair agents | 0 | +0 | 2026-12-16T03:10:51.006534+00:00 |
| Returned repairs | 0 | +0 | 2026-12-16T03:10:51.006534+00:00 |
| Primary free space | 52.93 GiB | -0.00 GiB | 2026-12-16T03:10:50.976250+00:00 |
| Data-volume free space | 0.62 GiB | +0.00 GiB | 2026-12-16T03:10:50.976250+00:00 |
| Run charges | $47.9173 | +$0.8039 | 2026-12-16T03:10:50.985448+00:00 |
| Project charges | $106.4478 | +$0.8039 | 2026-12-16T03:10:50.985448+00:00 |
| Pending reservations | $0.0000 | +$0.0000 | 2026-12-16T03:10:50.985448+00:00 |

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
