# SubstanceNet Parquet master progress

Updated UTC: 2026-12-15T09:28:41.152465+00:00

State: **running**. Stage **3/6**.

Run: `20261214T230036Z-parquet-master-125380b1`. Input revision: `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3`.

Current operation: Frozen Census geography batch drained

Remaining: Review the two descriptor conflicts, bind accepted receipts and lineage, continue outstanding readers, reconcile coverage and assemble the linked release.

Issue: 126 duplicate groups have matching payload digests, descriptors, row counts and dispositions despite different fingerprints. Two require review: one geography metadata difference and one LEHD lineage difference. Candidate outputs are not release coverage.

| Measure | Count |
|---|---:|
| bytes written | 23287343400 |
| concrete conversion exceptions | 0 |
| converted tables | 61751 |
| failed tables | 136 |
| held tables | 533 |
| known batch tables | 62420 |
| output written tables | 0 |
| pending batch tables | 0 |
| reader work remaining | unknown |
| records written | 1513835933 |
| reused parquet tables | 0 |
| running tables | 0 |
| unknown size receipts | 0 |
| usable structured tables | unknown |

Master spending epoch: `parquet-master-v1`. Run $6.2845 / $30; project $6.2845 / $200; pending reservations $0.0000.

Historical collection/census/cleanup spending is preserved in its original ledger.

[Machine-readable progress](master/first-2025-12/progress.json). Public data deposit is a separate action.
