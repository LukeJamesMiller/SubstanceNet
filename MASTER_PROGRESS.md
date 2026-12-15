# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T12:02:49.924351+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-56-gzip parallel batch

Remaining: Resolve 26,041 table dispositions and verify 17,688 schema-reference candidates and package membership; assemble and validate the linked release.

Issue: Outstanding source-role holds and selector failures remain. No upload-ready release has passed the gate.

| Measure | Count |
|---|---:|
| bytes written | 57808732285 |
| concrete conversion exceptions | 0 |
| converted tables | 78652 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 79702 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 5188210753 |
| reused parquet tables | 0 |
| running tables | 4 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $10.0167 / $30; project $10.0167 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
