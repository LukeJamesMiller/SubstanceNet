# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:56:30.990141+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-43-json batch drained

Remaining: Bind 15 incomplete identities to exact receipts, verify snapshot package membership, resolve CMS 2021–2024 transformation evidence, and complete pending reader and coverage work.

Issue: Original preflight matched 74,346 selected table identities by digest and size; 15 require receipts. CMS manifests have 87 validated logical ranges across eight editions; four editions have exact parser hash matches and four record the empty-file digest. Neither preflight is release coverage.

| Measure | Count |
|---|---:|
| bytes written | 24629911981 |
| concrete conversion exceptions | 0 |
| converted tables | 74312 |
| failed tables | 136 |
| held tables | 696 |
| known batch tables | 75144 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1514613727 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $7.2247 / $30; project $7.2247 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
