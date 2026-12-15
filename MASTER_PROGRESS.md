# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:05:10.980858+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-43-zip-csv batch drained

Remaining: Classify unmatched identities by original/derivative/reference role, convert remaining usable tables, resolve output and lineage gaps, then assemble linked packages.

Issue: 61,029 of 120,794 catalog table identities have at least one size-checked output candidate. 59,765 have no matching candidate and 27 manifest outputs need reconciliation; these counts are not release dispositions.

| Measure | Count |
|---|---:|
| bytes written | 21942245619 |
| concrete conversion exceptions | 0 |
| converted tables | 61007 |
| failed tables | 50 |
| held tables | 245 |
| known batch tables | 61302 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1403553621 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $4.6824 / $30; project $4.6824 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
