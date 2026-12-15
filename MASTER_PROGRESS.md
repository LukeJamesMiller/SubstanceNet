# SubstanceNet Parquet master progress

State: **running**. Stage **3/6: Convert native tables**.

Checkpoint: 2026-12-15 07:04:44 CST (0s ago)

**Current work:** Loading the Parquet master journal and exact input contracts

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,253 / 84,299 (98.8%) validated; 83,253 converted, 0 reused in batch journals |
| Batch remaining | 1,046 need attention: 230 failed, 816 held; 0 pending, 0 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running |
| Repair agents | 3 active / 3 requested; ceiling 3; 0 queued, 0 ready for coordinator, 0 blocked. Repair agents are investigating engineering blockers |
| Outputs | 5,437,947,826 records; 56.09 GiB in batch outputs |
| Budget | Run $14.10 / $30.00; $15.63 available this run. Project $14.10 / $200.00; reserved $0.28 |

Batch totals cover the tracked conversion jobs. Separately staged reuse and schema-only references require their own catalog dispositions. The batch percentage is not the whole-master percentage.

**Next:** Verify original payloads and derivative Parquet, adopt the verified tables, reconcile remaining source families, and assemble and validate the linked release.

**Issue:** None reported

## Active assignments

- Repair: auto-dbc2a22b5fcbd4df0dfc — Resolve row-58-gzip held jobs
- Repair: auto-7209eb24ef9785477ae1 — Resolve row-29-gzip failed jobs
- Repair: auto-e0174fc05e434c3ce2a7 — Resolve row-05-gzip held jobs

## Reported blockers

Sample from the published issue list; not a full classification.

- row-29-gzip: ValueError: Source selector is not a scoped source artifact path
- row-29-gzip: Requires source role or derivation reconciliation

GitHub publication: **published**. Package: Private batch; package not assembled.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable progress](master/first-2025-12/progress.json).
