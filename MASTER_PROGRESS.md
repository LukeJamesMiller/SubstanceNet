# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T10:06:24.910484+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census geography batch drained

Remaining: Review 17,688 schema-reference candidates and 28,744 other unmatched records; bind origins and verify outstanding aggregate lineage before release assembly.

Issue: Output candidates are not release coverage. The county-flow executable and CMS 2021–2024 parser identities remain unverified.

| Measure | Count |
|---|---:|
| bytes written | 24629923946 |
| concrete conversion exceptions | 0 |
| converted tables | 74313 |
| failed tables | 135 |
| held tables | 696 |
| known batch tables | 75144 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1514613903 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $7.9123 / $30; project $7.9123 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
