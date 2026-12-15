# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T11:02:30.811975+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-56-gzip parallel batch

Remaining: Resolve 28,241 table dispositions and verify package membership, including the separate 17,688 schema-reference candidates, before release assembly.

Issue: Row 58 has 100 new source-role holds. Row 29 has 80 scoped-selector failures and 20 source-role holds. These remain repair work, not permanent exceptions.

| Measure | Count |
|---|---:|
| bytes written | 33335245046 |
| concrete conversion exceptions | 0 |
| converted tables | 75141 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 76191 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 2341293123 |
| reused parquet tables | 0 |
| running tables | 4 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.8767 / $30; project $9.8767 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
