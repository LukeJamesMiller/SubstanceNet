# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T05:11:51.551899+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-35-zip-csv batch

Remaining: Resume the two interrupted selectors and drain pending work; reconcile held inputs, complete remaining native readers, and assemble and validate the release.

Issue: Two bounded commands reached their time limits. Each archive journal has one interrupted running receipt; FBI also has 17 held selectors. None count as validated.

| Measure | Count |
|---|---:|
| bytes written | 3395703985 |
| concrete conversion exceptions | 0 |
| converted tables | 25208 |
| reader work remaining | unknown |
| records written | 82299352 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $3.9865 / $30; project $3.9865 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
