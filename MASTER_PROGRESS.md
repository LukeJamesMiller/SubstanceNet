# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T12:34:42.351574+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-59-json batch drained

Remaining: Bind production receipts, reconcile residual source families and link exact originals before release assembly.

Issue: The incremental inventory has 37,492 catalog tables without matching output candidates; these need disposition and are not classified as permanent exceptions.

| Measure | Count |
|---|---:|
| bytes written | 60222257104 |
| concrete conversion exceptions | 0 |
| converted tables | 83253 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 84299 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 5437947826 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $12.1227 / $30; project $12.1227 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
