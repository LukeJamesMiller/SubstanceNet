# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**Final product:** Source-native Parquet, a sibling source-document map linking native records and fields to their retained inputs, and a read-only access interface. Original-file packaging and public upload readiness are tracked separately.

**Recorded state:** failed. **Stage:** Convert native tables.

**Checkpoint:** 2026-12-15 13:38:25 CST (2026-12-15 19:38:25 UTC). Saved observation; live process state is unverified.

**Work at checkpoint:** Converting eligible retained census tables across source families

| Measure | Status |
|---|---|
| File processing | ~66.2% files complete (23,345 / 35,245 data files). [File counts and basis](MASTER_PROGRESS.md#file-processing-estimate). |
| Final assembly | Source-document companion prepared: 83,328 tables, 23,598 source documents, 0 unresolved links; whole-master verification remains open |
| Read-only access | No completed read-only access demonstration recorded |
| Conversion workers | 1 active / 8 requested; ceiling 8, admitted 1. Resource admission: memory headroom 4754141184 bytes, next minimum 252399616; disk headroom 45297664 bytes, next minimum 536871410 |
| Engineering agents | 3 active / 3 requested; ceiling 3; 0 queued, 22 returned for coordinator, 29 blocked task records. Independent repairs are executing |
| Recent advancement | 59 original tasks resolved; 0 existing outputs adopted [Interval and evidence](MASTER_PROGRESS.md#recent-advancement). Last recorded advancement: 2026-12-15 13:38:25 CST (2026-12-15 19:38:25 UTC). |
| Blocker | CompactionBudgetError: Binding instructions and current work memory require 120626 bytes; the input budget is 120000. Reduce referenced document text or redundant working-memory detail; instructions were not dropped. [Duration and actions](MASTER_PROGRESS.md#blockers-and-owner-action). |
| Owner action | No required owner decision is identified by this checkpoint. [Open questions](QUESTIONS.md#open-questions). |
| Budget | Run $16.72 / $60.00; $42.89 available this run; reserved $0.39. Project $75.25 / $200.00; $124.36 remaining after reservations; reserved $0.39 |

**Last recorded plan:** Resolve canonical coverage, assemble linked inventories, test access against the actual package, and verify before publication.

[Milestones](MASTER_PROGRESS.md#deliverable-milestones) · [Worker assignments](MASTER_PROGRESS.md#worker-assignments) · [Source-family outcomes](MASTER_PROGRESS.md#source-family-outcomes) · [Failures and holds](MASTER_PROGRESS.md#blockers-and-owner-action) · [Supporting counts](MASTER_PROGRESS.md#supporting-counts) · [Owner commands](MASTER.md#owner-commands)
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
