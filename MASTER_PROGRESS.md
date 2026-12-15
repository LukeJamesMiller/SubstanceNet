# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T10:39:00.621485+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-02-gzip batch drained

Remaining: Bind new receipts to frozen table identities; continue native readers and conversions, then reconcile, package and validate the release.

Issue: The reconciliation command exceeded its tool timeout before emitting a summary. The conversion receipts are retained; the 76 candidates are not yet counted as release coverage.

| Measure | Count |
|---|---:|
| bytes written | 28504472513 |
| concrete conversion exceptions | 0 |
| converted tables | 74481 |
| failed tables | 150 |
| held tables | 696 |
| known batch tables | 75327 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1662577298 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.3618 / $30; project $9.3618 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
