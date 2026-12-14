# SubstanceNet Parquet master progress

Updated UTC: 2026-12-14T23:07:04.290375+00:00

State: **running**. Stage **2/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Direct production slice validated

Remaining: Map actual archive member layouts, validate a production aggregate trace, implement remaining readers, then convert, reconcile, package and validate.

Issue: The ZIP test was synthetic and adds no measured production coverage. The release is not upload-ready.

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

Master spending epoch: `parquet-master-v1`. Run $0.3996 / $30; project $0.3996 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
