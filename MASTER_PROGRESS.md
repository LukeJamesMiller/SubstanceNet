# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T12:08:40.845893+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-56-gzip batch drained

Remaining: Reconcile 24,066 table dispositions and verify 17,688 schema-reference candidates, then assemble the linked release.

Issue: Remaining reader and lineage work is unresolved. Production volume reports 59 GiB free; package capacity must be checked against measured output.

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

Master spending epoch: `parquet-master-v1`. Run $10.0269 / $30; project $10.0269 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
