# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T11:15:46.927726+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-56-gzip parallel batch

Remaining: Bind the new receipts to the frozen catalog, reconcile the remaining table and schema-reference dispositions, and assemble and validate the linked release.

Issue: Earlier source-role holds and scoped-selector failures remain unresolved. Batch validation does not establish release coverage.

| Measure | Count |
|---|---:|
| bytes written | 38305293651 |
| concrete conversion exceptions | 0 |
| converted tables | 75815 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 76865 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 2918947546 |
| reused parquet tables | 0 |
| running tables | 4 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.9711 / $30; project $9.9711 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
