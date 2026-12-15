# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T12:32:32.946513+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-59-json parallel batch

Remaining: Implement and validate the row 59 feature-archive reader; reconcile the other residual families and link originals before assembling the release.

Issue: TimeoutError: The selected command timeout elapsed; existing outputs and journal are retained.

| Measure | Count |
|---|---:|
| bytes written | 60096680567 |
| concrete conversion exceptions | 0 |
| converted tables | 81460 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 82509 |
| output written tables | 0 |
| pending batch tables | 3 |
| reader work remaining | unknown |
| records written | 5437434021 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $12.0635 / $30; project $12.0635 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
