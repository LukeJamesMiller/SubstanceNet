# SubstanceNet status

## Current phase: Parquet master interface

Build source-native Parquet, indexed provenance and the linked release package from the closed `first-2025-12` collection. Frozen evidence: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`. The collection has 55 selected sources, including 54 data-bearing sources and the documented NPPES exclusion.

The generated checkpoint below provides current work, completed/total jobs and worker counts. A saved checkpoint is not a live process probe. Distinct catalog coverage remains separate from conversion-batch completion.

[Launch and monitoring](MASTER.md) · [December 15 runtime repair](docs/master/RUNTIME_REPAIR_20261215.md) · [Full master contract](protocols/parquet_master_handoff.md)

## Completed stages

- Collection closeout: December 12, 2026. [Dispositions](collection_records/execution/collection-closeout.json).
- Census: `20261213T174700Z-census-936e0976`, complete with limitations. 55 sources assessed, 120,794 native table/partition records, 245,467 source-qualified fields. These are inventory counts. [Manifest](census/first-2025-12/MANIFEST.json).
- Storage cleanup: `44f47fb56c17eb047092`, complete. All 179,256 inventoried files preserved off-host. [Restoration index](storage/cleanup/44f47fb56c17eb047092/AUDIT.json).

The [previous status](docs/history/pre-master-20261214/STATUS.md) retains the final census and cleanup reporting. Their historical flags do not reopen those tasks.

<!-- substancenet-master:start -->
## Parquet master

**Runtime update awaiting activation:** The owner confirmed the droplet is stopped for the December 15 supervisor repair. The figures below are the last published execution checkpoint, before that stop. The next running supervisor will replace this notice and checkpoint.

State: **running**. Checkpoint: 2026-12-15 06:50:42 CST (8m 8s ago)

**Current:** Bound the 2020–2024 ACS derivatives to exact frozen original receipts and ordered Release-asset routes.

- **Tracked jobs:** 83,253 / 84,299 (98.8%) validated; 83,253 converted, 0 reused in batch journals.
- **Whole collection:** 120,794 frozen catalog entries; whole-master coverage has not been reconciled.
- **Conversion workers:** 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running.
- **Repair agents:** Not reported; this checkpoint has no repair-agent telemetry.

[Work totals, blockers, assignments and spending](MASTER_PROGRESS.md)
<!-- substancenet-master:end -->
