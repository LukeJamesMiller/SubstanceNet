# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T11:08:50.400986+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-56-gzip parallel batch

Remaining: Resolve 27,891 outstanding table dispositions, verify the separate 17,688 schema-reference candidates and package membership, then assemble and validate the release.

Issue: Source-role holds and scoped-selector failures from earlier batches remain unresolved; this is not release coverage.

| Measure | Count |
|---|---:|
| bytes written | 35635988507 |
| concrete conversion exceptions | 0 |
| converted tables | 75443 |
| failed tables | 230 |
| held tables | 816 |
| known batch tables | 76493 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 2607830234 |
| reused parquet tables | 0 |
| running tables | 4 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $9.9447 / $30; project $9.9447 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
