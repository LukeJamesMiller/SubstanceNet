# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T00:37:27.553857+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-46-zip-csv batch

Remaining: Convert remaining native tables, reconcile failed selectors and lineage, then assemble and validate the linked release.

Issue: Five FBI jobs in this partition failed source-path scoping. They remain pending repair, not permanent exceptions.

| Measure | Count |
|---|---:|
| bytes written | 393825472 |
| concrete conversion exceptions | 0 |
| converted tables | 595 |
| reader work remaining | unknown |
| records written | 29530990 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $3.8427 / $30; project $3.8427 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
