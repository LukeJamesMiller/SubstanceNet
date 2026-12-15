# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:50:57.707237+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-43-json batch drained

Remaining: Inspect the one table with two receipt-backed candidates; verify original package membership and aggregate lineage; continue reader and disposition work for 28,745 unmatched cases.

Issue: Of 178 candidates without parallel receipts, 50 matched committed checkpoint receipts and 128 had no validation receipt. Across 128 duplicate groups, 127 have one receipt-backed candidate and one has two. Receipt binding does not establish release coverage.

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

Master spending epoch: `parquet-master-v1`. Run $6.7899 / $30; project $6.7899 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
