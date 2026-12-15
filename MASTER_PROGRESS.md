# SubstanceNet Parquet master progress

State: **blocked_budget**. Stage **3/6: Convert native tables**.

Checkpoint: 2026-12-15 09:36:18 CST (0s ago)

**Current work:** Identify export interface for integrating classified archive references

| Measure | Status |
|---|---|
| Tracked batch jobs | 83,350 / 84,388 (98.8%) validated; 83,350 converted, 0 reused in batch journals |
| Batch remaining | 1,038 need attention: 222 failed, 816 held; 0 pending, 0 running, 0 awaiting validation |
| Whole collection | 120,794 frozen catalog entries; whole-master coverage has not been reconciled |
| Conversion workers | 0 active / 8 requested; ceiling 8, admitted unknown. No foreground conversion command is running |
| Repair agents | 0 active / 3 requested; ceiling 3; 0 queued, 4 ready for coordinator, 21 blocked. Repair results await supervisor application/review |
| Outputs | 5,443,087,198 records; 56.38 GiB in batch outputs |
| Budget | Run $29.34 / $30.00; $0.66 available this run. Project $29.34 / $200.00; reserved $0.00 |

Batch totals cover the tracked conversion jobs. Separately staged reuse and schema-only references require their own catalog dispositions. The batch percentage is not the whole-master percentage.

**Next:** Verify original payloads and derivative Parquet, adopt the verified tables, reconcile remaining source families, and assemble and validate the linked release.

**Issue:** BudgetExceeded: Request reservation $0.707720 exceeds the remaining allowance $0.661819.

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
