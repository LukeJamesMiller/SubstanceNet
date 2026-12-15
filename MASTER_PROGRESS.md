# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:11:26.876612+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-59-zip-csv batch drained

Remaining: Implement native original feature-page readers and resolve the other reader, lineage, and role gaps; reconcile frozen coverage and assemble linked packages.

Issue: The current batch journal reports 50 failed and 245 held tables; these are not release-wide coverage counts.

| Measure | Count |
|---|---:|
| bytes written | 22309927256 |
| concrete conversion exceptions | 0 |
| converted tables | 61116 |
| failed tables | 50 |
| held tables | 245 |
| known batch tables | 61411 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1442901843 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $5.0443 / $30; project $5.0443 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
