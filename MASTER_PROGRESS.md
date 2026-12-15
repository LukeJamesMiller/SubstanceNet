# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T10:16:08.668167+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-18-csv batch drained

Remaining: Resolve remaining CMS originals and selector conflicts, continue other table families, then reconcile coverage and build and validate the linked release.

Issue: CMS batch logged 15 whole-asset selector conflicts and five missing cleanup receipt matches requiring retained release receipt resolution. Converted outputs are local and not yet packaged.

| Measure | Count |
|---|---:|
| bytes written | 26530949686 |
| concrete conversion exceptions | 0 |
| converted tables | 74400 |
| failed tables | 155 |
| held tables | 696 |
| known batch tables | 75251 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1524894817 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $8.7176 / $30; project $8.7176 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
