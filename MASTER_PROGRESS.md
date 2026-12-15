# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:30:28.477447+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-47-gzip batch drained

Remaining: Drain remaining batches, resolve held source inputs and reader gaps, reconcile provenance and assemble the release.

Issue: Five tasks were held in the second batch; there were no new conversion failures in either invocation. These are batch results, not final coverage.

| Measure | Count |
|---|---:|
| bytes written | 23454166419 |
| concrete conversion exceptions | 0 |
| converted tables | 63346 |
| failed tables | 136 |
| held tables | 538 |
| known batch tables | 64020 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1513935219 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $6.3137 / $30; project $6.3137 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
