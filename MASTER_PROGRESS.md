# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T10:22:54.447369+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-18-csv batch drained

Remaining: Resolve remaining CMS originals and selector conflicts, continue other table families, then reconcile coverage and build and validate the linked release.

Issue: TimeoutError: The selected command timeout elapsed; existing outputs and journal are retained.

| Measure | Count |
|---|---:|
| bytes written | 27759145430 |
| concrete conversion exceptions | 0 |
| converted tables | 74405 |
| failed tables | 150 |
| held tables | 696 |
| known batch tables | 75251 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1531552723 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.0037 / $30; project $9.0037 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
