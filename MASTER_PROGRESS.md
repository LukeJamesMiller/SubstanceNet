# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:23:57.172868+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Reconciled current native outputs against frozen table identities

Remaining: Resolve duplicate candidates, bind receipts and lineage, continue outstanding reader families, and assemble and validate the linked release.

Issue: 61,591 of 120,794 frozen tables have candidate outputs; 59,203 have no matching output, including 17,688 DDL reference candidates that are not yet final dispositions. This is not release coverage.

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

Master spending epoch: `parquet-master-v1`. Run $5.9092 / $30; project $5.9092 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
