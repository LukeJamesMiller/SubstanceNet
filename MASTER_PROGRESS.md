# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T08:58:57.526579+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-56-gzip batch drained

Remaining: Continue original conversion, bind exact recipes for derived products, reconcile independent receipts, and package and validate the release.

Issue: 49 failed and 245 held jobs in the parallel journal; 48 new holds in rows 47 and 58 require source-role or derivation reconciliation, not retries of unchanged inputs.

| Measure | Count |
|---|---:|
| bytes written | 21742753120 |
| concrete conversion exceptions | 0 |
| converted tables | 60834 |
| failed tables | 49 |
| held tables | 245 |
| known batch tables | 61128 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1382369970 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $4.4612 / $30; project $4.4612 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
