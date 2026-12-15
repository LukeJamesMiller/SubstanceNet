# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T10:52:59.001636+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-02-gzip batch drained

Remaining: The latest reconciliation identifies 28,373 tables still needing dispositions and 17,688 schema-reference candidates. Complete reader and lineage work before assembling and validating the linked release.

Issue: The LEHD resume check reused the existing adoption slice; it did not resolve the remaining row 56 Parquet and compressed CSV entries.

| Measure | Count |
|---|---:|
| bytes written | 30425304199 |
| concrete conversion exceptions | 0 |
| converted tables | 74684 |
| failed tables | 150 |
| held tables | 696 |
| known batch tables | 75530 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 2003397621 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.6326 / $30; project $9.6326 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
