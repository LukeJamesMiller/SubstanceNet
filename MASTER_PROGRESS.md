# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T08:51:40.351775+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-46-zip-csv batch drained

Remaining: Reconcile the interrupted archive entries against dispatch eligibility, investigate holds and failures, convert outstanding native tables, and assemble and validate the linked release.

Issue: Both pending-only invocations returned drained without processing any work. This does not establish that the interrupted selectors were recovered or that either archive family is complete.

| Measure | Count |
|---|---:|
| bytes written | 20437739135 |
| concrete conversion exceptions | 0 |
| converted tables | 59925 |
| failed tables | 49 |
| held tables | 197 |
| known batch tables | 60171 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1232944446 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $4.1214 / $30; project $4.1214 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
