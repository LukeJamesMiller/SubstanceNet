# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T12:49:27.552945+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-59-json batch drained

Remaining: Verify and adopt derivative payloads; resolve original package references; reconcile residual families and validate the linked release.

Issue: The selector index is dependency evidence, not release coverage. Original package resolution and ACS payload adoption are pending.

| Measure | Count |
|---|---:|
| bytes written | 60222257104 |
| concrete conversion exceptions | 0 |
| converted tables | 83253 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 84299 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 5437947826 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Workers: **0 active**, unknown admitted, target 8, ceiling 8.

Admission reason: No foreground conversion command is running. Target selection: Use the authorized ceiling; measured admission governs active workers.

Master spending epoch: `parquet-master-v1`. Run $13.8766 / $30; project $13.8766 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
