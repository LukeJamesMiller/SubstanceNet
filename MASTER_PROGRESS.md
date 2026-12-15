# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:00:39.387757+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-43-zip-csv batch drained

Remaining: Resolve population artifact binding and remaining reader/derivation gaps; reconcile independent receipts and assemble the release.

Issue: Parallel journal reports 61,007 validated conversions, 50 failed jobs and 245 held jobs. These are batch counts, not complete release coverage.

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

Master spending epoch: `parquet-master-v1`. Run $4.5663 / $30; project $4.5663 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
