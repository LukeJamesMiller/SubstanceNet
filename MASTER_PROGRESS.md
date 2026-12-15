# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T10:28:50.388089+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-18-csv batch drained

Remaining: Resolve remaining table dispositions and convert usable tables; bind aggregate lineage, assemble packages and run the release gate.

Issue: 74,454 frozen tables have selected validated builds. Of 46,340 without selected builds, 17,688 are bound FBI DDL schema references and 28,652 still need disposition. These are not release coverage counts.

| Measure | Count |
|---|---:|
| bytes written | 27759145430 |
| concrete conversion exceptions | 0 |
| converted tables | 74405 |
| failed tables | 150 |
| held tables | 696 |
| known batch tables | 75251 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1531552723 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.1326 / $30; project $9.1326 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
