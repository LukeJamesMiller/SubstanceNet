# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T08:47:34.112163+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-46-zip-csv parallel batch

Remaining: Resume the two interrupted selectors and drain pending work; reconcile held inputs, complete remaining native readers, and assemble and validate the release.

Issue: Two bounded commands reached their time limits. Each archive journal has one interrupted running receipt; FBI also has 17 held selectors. None count as validated.

| Measure | Count |
|---|---:|
| bytes written | 19636750565 |
| concrete conversion exceptions | 0 |
| converted tables | 58554 |
| failed tables | 49 |
| held tables | 197 |
| known batch tables | 58837 |
| output written tables | 0 |
| pending batch tables | 30 |
| reader work remaining | unknown |
| records written | 1172992615 |
| reused parquet tables | 0 |
| running tables | 7 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $3.9865 / $30; project $3.9865 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
