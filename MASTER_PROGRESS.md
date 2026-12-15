# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T12:09:12.208703+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-56-gzip batch drained

Remaining: Resolve 24,066 remaining table dispositions and verify original-package references before release assembly.

Issue: The DDL check verifies catalog evidence, not package availability. Reader, lineage and package capacity work remains.

| Measure | Count |
|---|---:|
| bytes written | 59945700211 |
| concrete conversion exceptions | 0 |
| converted tables | 78991 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 80037 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 5436212986 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $10.1047 / $30; project $10.1047 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
