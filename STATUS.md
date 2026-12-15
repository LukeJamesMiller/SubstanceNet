# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**Final product:** Source-native Parquet, a sibling source-document map linking native records and fields to their retained inputs, and a read-only access interface. Original-file packaging and public upload readiness are tracked separately.

**Recorded state:** blocked_budget. **Stage:** Account for tables and provenance.

**Checkpoint:** 2026-12-15 13:24:20 CST (2026-12-15 19:24:20 UTC). Saved observation; live process state is unverified.

**Work at checkpoint:** Importing retained conversion receipts

| Measure | Status |
|---|---|
| File processing | ~65.5% files complete (23,103 / 35,245 data files). [File counts and basis](MASTER_PROGRESS.md#file-processing-estimate). |
| Final assembly | No completed master/source-document assembly recorded |
| Read-only access | No completed read-only access demonstration recorded |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted 0. Importing retained conversion receipts |
| Engineering agents | 3 active / 3 requested; ceiling 3; 0 queued, 2 returned for coordinator, 29 blocked task records. Independent repairs are executing |
| Recent advancement | 0 original tasks resolved; 0 existing outputs adopted [Interval and evidence](MASTER_PROGRESS.md#recent-advancement). Last recorded advancement: 2026-12-15 13:24:14 CST (2026-12-15 19:24:14 UTC); 6s elapsed through this checkpoint. |
| Blocker | BudgetExceeded: Request reservation $2.956300 exceeds the remaining allowance $1.047170. [Duration and actions](MASTER_PROGRESS.md#blockers-and-owner-action). |
| Owner action | Change the total allowance with `substancenet budget`, then resume the same run with `substancenet resume`, or explicitly start a new run. Saving a budget does not start work. Routine development and deterministic work remain authorized. [Owner commands](MASTER.md#owner-commands). |
| Budget | Run $58.52 / $60.00; $1.05 available this run; reserved $0.43. Project $58.52 / $200.00; $141.05 remaining after reservations; reserved $0.43 |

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
