# SubstanceNet Parquet master progress

**Runtime update awaiting activation:** The owner confirmed the droplet is stopped for the December 15 supervisor repair. The figures below are the last published execution checkpoint, before that stop. The next running supervisor will replace this notice and checkpoint.

State: **running**. Stage **3/6: Convert native tables**.

Checkpoint: 2026-12-15 06:50:42 CST (8m 8s ago)

**Current work:** Bound the 2020–2024 ACS derivatives to exact frozen original receipts and ordered Release-asset routes.

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,253 / 84,299 (98.8%) validated; 83,253 converted, 0 reused in batch journals |
| Batch remaining | 1,046 need attention: 230 failed, 816 held; 0 pending, 0 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running |
| Repair agents | Not reported; this checkpoint has no repair-agent telemetry |
| Outputs | 5,437,947,826 records; 56.09 GiB in batch outputs |
| Budget | Run $14.04 / $30.00; $15.96 available this run. Project $14.04 / $200.00; reserved $0.00 |

Batch totals cover the tracked conversion jobs. Separately staged reuse and schema-only references require their own catalog dispositions. The batch percentage is not the whole-master percentage.

**Next:** Verify original payloads and derivative Parquet, adopt the verified tables, reconcile remaining source families, and assemble and validate the linked release.

**Issue:** Receipt routing is verified; remote payload integrity, package membership, and release coverage are not yet established.

## Reported blockers

Sample from the published issue list; not a full classification.

- row-29-gzip: ValueError: Source selector is not a scoped source artifact path
- row-29-gzip: Requires source role or derivation reconciliation

GitHub publication: **published**. Package: Private batch; package not assembled.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable progress](master/first-2025-12/progress.json).
