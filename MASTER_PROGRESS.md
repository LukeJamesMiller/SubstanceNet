# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:21:55.829966+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-47-gzip batch drained

Remaining: Reconcile outputs against the frozen catalogs, continue remaining reader families and held/failed jobs, and assemble and validate linked release packages.

Issue: The batch journal records 61,542 conversions, 50 failures, and 218 holds across 61,810 known batch tables. These are batch counts, not full catalog coverage.

| Measure | Count |
|---|---:|
| bytes written | 22667189312 |
| concrete conversion exceptions | 0 |
| converted tables | 61542 |
| failed tables | 50 |
| held tables | 218 |
| known batch tables | 61810 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1442915548 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $5.8234 / $30; project $5.8234 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
