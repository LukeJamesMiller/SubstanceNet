# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:47:44.926095+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census row-38-gzip batch drained

Remaining: Bind candidate outputs to release dispositions, verify 17,688 schema-reference candidates, and resolve 28,745 remaining disposition or reader cases before packaging.

Issue: Two-worker follow-up batches for source rows 22, 34, and 38 added 111 holds and no conversions. The source-role guard requires derivation evidence; unchanged retries will not resolve it.

| Measure | Count |
|---|---:|
| bytes written | 24629911981 |
| concrete conversion exceptions | 0 |
| converted tables | 74312 |
| failed tables | 136 |
| held tables | 696 |
| known batch tables | 75144 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1514613727 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $6.4364 / $30; project $6.4364 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
