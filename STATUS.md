# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**Final product:** Source-native Parquet, indexed record/field provenance, a read-only access interface, and one linked, upload-ready collection of originals, data and code.

**Recorded state:** blocked_budget. **Stage:** Convert native tables.

**Checkpoint:** 2026-12-15 09:36:18 CST (2026-12-15 15:36:18 UTC). Saved observation; live process state is unverified.

**Work at checkpoint:** Identify export interface for integrating classified archive references

| Measure | Status |
|---|---|
| Overall completion | Not yet defensibly estimated. [Basis and missing evidence](MASTER_PROGRESS.md#overall-completion-estimate). |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running |
| Engineering agents | 0 active / 3 requested; ceiling 3; 0 queued, 4 returned for coordinator, 21 blocked task records. Repair results await supervisor application/review |
| Recent advancement | No measured advancement interval was retained in this checkpoint. [Interval and evidence](MASTER_PROGRESS.md#recent-advancement). |
| Blocker | BudgetExceeded: Request reservation $0.707720 exceeds the remaining allowance $0.661819. [Duration and actions](MASTER_PROGRESS.md#blockers-and-owner-action). |
| Owner action | Change the total allowance with `substancenet budget`, then resume the same run with `substancenet resume`, or explicitly start a new run. Saving a budget does not start work. Routine development and deterministic work remain authorized. [Owner commands](MASTER.md#owner-commands). |
| Budget | Run $29.34 / $30.00; $0.66 available this run; reserved $0.00. Project $29.34 / $200.00; $170.66 remaining after reservations; reserved $0.00 |

**Last recorded plan:** Verify original payloads and derivative Parquet, adopt the verified tables, reconcile remaining source families, and assemble and validate the linked release.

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
