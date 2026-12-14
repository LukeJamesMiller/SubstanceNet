# SubstanceNet Parquet master progress

Updated UTC: 2026-12-14T23:12:18.227093+00:00

State: **running**. Stage **2/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Direct production slice validated

Remaining: Bind array reader to frozen layouts; implement workbook, database, geospatial and structured-document readers; execute conversion and reconcile, package and validate the release.

Issue: Array reader has not yet been validated on a production table. Historical executable aggregate recipe remains missing; release not assembled.

| Measure | Count |
|---|---:|
| bytes read | unknown |
| bytes written | unknown |
| concrete conversion exceptions | 0 |
| converted tables | 1 |
| raw objects packaged | 0 |
| raw objects total | unknown |
| reader work remaining | unknown |
| records written | 18968 |
| reused parquet tables | 0 |
| selected sources | 55 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $0.9774 / $30; project $0.9774 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
