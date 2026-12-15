# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T08:54:12.992684+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-09-csv batch drained

Remaining: Reconcile outstanding tables against frozen catalogs, resolve failed and held jobs, complete remaining readers, and assemble and validate the linked release.

Issue: The batch journal records 53 failed and 197 held tables. These are not final exceptions; release coverage is not yet reconciled.

| Measure | Count |
|---|---:|
| bytes written | 20478893451 |
| concrete conversion exceptions | 0 |
| converted tables | 60542 |
| failed tables | 53 |
| held tables | 197 |
| known batch tables | 60792 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1236602384 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $4.3419 / $30; project $4.3419 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
