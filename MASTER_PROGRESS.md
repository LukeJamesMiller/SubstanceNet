# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T10:50:06.977045+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-02-gzip parallel batch

Remaining: Resolve 28,576 table dispositions and reconcile 17,688 schema-reference candidates, then package originals and validate the linked release.

Issue: Selected builds are not release coverage; no upload-ready release has passed the completion gate.

| Measure | Count |
|---|---:|
| bytes written | 30187701894 |
| concrete conversion exceptions | 0 |
| converted tables | 74658 |
| failed tables | 150 |
| held tables | 696 |
| known batch tables | 75508 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1962141955 |
| reused parquet tables | 0 |
| running tables | 4 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.4664 / $30; project $9.4664 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
