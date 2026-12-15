# SubstanceNet Parquet master progress

State: **running**. Stage **3/6: Convert native tables**.

Checkpoint: 2026-12-15 09:25:32 CST (0s ago)

**Current work:** Loading the Parquet master journal and exact input contracts

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,261 / 84,299 (98.8%) validated; 83,261 converted, 0 reused in batch journals |
| Batch remaining | 1,038 need attention: 222 failed, 816 held; 0 pending, 0 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running |
| Repair agents | 1 active / 3 requested; ceiling 3; 0 queued, 2 ready for coordinator, 12 blocked. Repair agents are investigating engineering blockers |
| Outputs | 5,442,419,390 records; 56.37 GiB in batch outputs |
| Budget | Run $18.68 / $30.00; $11.21 available this run. Project $18.68 / $200.00; reserved $0.11 |

Batch totals cover the tracked conversion jobs. Separately staged reuse and schema-only references require their own catalog dispositions. The batch percentage is not the whole-master percentage.

**Next:** Verify original payloads and derivative Parquet, adopt the verified tables, reconcile remaining source families, and assemble and validate the linked release.

**Issue:** None reported

## Active assignments

- Repair: auto-dbc2a22b5fcbd4df0dfc-evidence-v2 — Resolve ACS county-to-county migration flows (row-58-gzip) held jobs

## Reported blockers

Sample from the published issue list; not a full classification.

- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x8d in position 1927: invalid start byte
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 7743: invalid start byte
- CMS Provider of Services file (row-29-csv): UnicodeDecodeError: 'utf-8' codec can't decode byte 0x96 in position 3136: invalid start byte

## Repair tasks requiring coordinator action

- Resolve ACS county-to-county migration flows (row-58-gzip) held jobs: Kansas extract needs exact frozen manifest lineage; no reader change or retry justified yet.
- Resolve CMS Provider of Services file (row-29-gzip) failed jobs: Exact scoped selector not established; obtain indexed asset identity before authorizing retry.
- Resolve HUD Continuum of Care boundary files (row-05-gzip) held jobs: Need digest-qualified frozen CART input and recipe before relaxing role gate; no retry.

GitHub publication: **published**. Package: Private batch; package not assembled.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

[Machine-readable progress](master/first-2025-12/progress.json).
