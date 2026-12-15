# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:09:04.167948+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-57-zip-csv batch drained

Remaining: Resolve remaining reader, role and lineage gaps; reconcile frozen coverage, assemble linked packages and validate the release.

Issue: The batch journal reports 50 failed and 315 held tasks, including 70 row 59 lineage review holds. These are batch counts, not release coverage.

| Measure | Count |
|---|---:|
| bytes written | 21964736383 |
| concrete conversion exceptions | 0 |
| converted tables | 61046 |
| failed tables | 50 |
| held tables | 315 |
| known batch tables | 61411 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1405033858 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $4.9179 / $30; project $4.9179 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
