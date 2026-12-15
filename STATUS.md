# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**Final product:** Source-native Parquet, indexed record/field provenance, a read-only access interface, and one linked, upload-ready collection of originals, data and code.

**Recorded state:** running. **Stage:** Convert native tables.

**Checkpoint:** 2026-12-15 12:16:04 CST (2026-12-15 18:16:04 UTC). Saved observation; live process state is unverified.

**Work at checkpoint:** Validated and canonically adopted two private CBP tables covering 965,481 records; last coordinator invocation drained after one worker.

| Measure | Status |
|---|---|
| Overall completion | Not yet defensibly estimated. [Basis and missing evidence](MASTER_PROGRESS.md#overall-completion-estimate). |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running |
| Engineering agents | 1 active / 3 requested; ceiling 3; 0 queued, 2 returned for coordinator, 27 blocked task records. Repair agents are investigating engineering blockers |
| Recent advancement | 0 original tasks resolved; 0 existing outputs adopted [Interval and evidence](MASTER_PROGRESS.md#recent-advancement). Last recorded advancement: 2026-12-15 12:15:44 CST (2026-12-15 18:15:44 UTC); 19s elapsed through this checkpoint. |
| Blocker | CBP upstream transformations remain unproved; private output cannot be promoted. Release root lacks the linked inventory needed for a real access test. [Duration and actions](MASTER_PROGRESS.md#blockers-and-owner-action). |
| Owner action | No required owner decision is identified by this checkpoint. [Open questions](QUESTIONS.md#open-questions). |
| Budget | Run $40.74 / $60.00; $18.61 available this run; reserved $0.65. Project $40.74 / $200.00; $158.61 remaining after reservations; reserved $0.65 |

**Last recorded plan:** Reconcile canonical dispositions and exact lineage, assemble root inventory and provenance index, then exercise access and verify the linked package.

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
