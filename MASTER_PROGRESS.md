# SubstanceNet Parquet master progress

Updated UTC: 2026-12-14T23:43:11.807349+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-58-xlsx batch

Remaining: Continue pending row 58 worksheets, resolve failed workbooks and remaining reader families, then reconcile coverage and assemble the linked release.

Issue: Earlier workbook failures remain: source selector mismatches in rows 27 and 40, worksheet selector mismatch in row 42, and out-of-schema cells in row 55.

| Measure | Count |
|---|---:|
| bytes written | 26406266 |
| concrete conversion exceptions | 0 |
| converted tables | 100 |
| reader work remaining | unknown |
| records written | 646802 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $2.6362 / $30; project $2.6362 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
