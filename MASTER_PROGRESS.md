# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:36:04.212954+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-47-gzip batch drained

Remaining: Continue remaining partitions, implement the FCC JSON layout and other missing readers, reconcile lineage and package the release.

Issue: Current FCC batch selected no work: its JSON reader allowlist has no row-50 layout. The FCC tables are not classified as exceptions.

| Measure | Count |
|---|---:|
| bytes written | 23989814229 |
| concrete conversion exceptions | 0 |
| converted tables | 68326 |
| failed tables | 136 |
| held tables | 558 |
| known batch tables | 69020 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1514243395 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $6.3412 / $30; project $6.3412 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
