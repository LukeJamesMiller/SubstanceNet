# SubstanceNet status

<!-- substancenet-master:start -->
## Parquet master

**Final product:** Source-native Parquet, indexed record/field provenance, a read-only access interface, and one linked, upload-ready collection of originals, data and code.

**Recorded state:** failed. **Stage:** Convert native tables.

**Checkpoint:** 2026-12-15 11:59:29 CST (2026-12-15 17:59:29 UTC). Saved observation; live process state is unverified.

**Work at checkpoint:** Check live master checkpoint and release artifacts

| Measure | Status |
|---|---|
| Overall completion | Not yet defensibly estimated. [Basis and missing evidence](MASTER_PROGRESS.md#overall-completion-estimate). |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running |
| Engineering agents | 1 active / 3 requested; ceiling 3; 0 queued, 2 returned for coordinator, 26 blocked task records. Repair agents are investigating engineering blockers |
| Recent advancement | 1 original tasks resolved; 1 existing outputs adopted [Interval and evidence](MASTER_PROGRESS.md#recent-advancement). Last recorded advancement: 2026-12-15 11:59:05 CST (2026-12-15 17:59:05 UTC); 24s elapsed through this checkpoint. |
| Blocker | CompactionBudgetError: The newest complete exchange cannot fit with the binding instructions and current work memory. Its reasoning, arguments, or non-text result are indivisible; use a durable artifact reference for oversized results or explicitly raise repair_max_input_bytes. No API request was made. [Duration and actions](MASTER_PROGRESS.md#blockers-and-owner-action). |
| Owner action | No required owner decision is identified by this checkpoint. [Open questions](QUESTIONS.md#open-questions). |
| Budget | Run $34.14 / $60.00; $25.32 available this run; reserved $0.54. Project $34.14 / $200.00; $165.32 remaining after reservations; reserved $0.54 |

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
