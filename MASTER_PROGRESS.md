# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:44:07.775272+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-47-gzip batch drained

Remaining: Reconcile these receipts with the frozen catalog, resolve held inputs and remaining reader families, then package and validate the release.

Issue: The last partition submitted 1,013 groups under a 2,500-table limit. This exhausts that invocation's eligible selection, not the frozen ACS inventory or release coverage.

| Measure | Count |
|---|---:|
| bytes written | 24629911981 |
| concrete conversion exceptions | 0 |
| converted tables | 74312 |
| failed tables | 136 |
| held tables | 585 |
| known batch tables | 75033 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1514613727 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $6.3560 / $30; project $6.3560 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
