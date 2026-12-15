# SubstanceNet status

## Parquet master interface

State: **prepared; production run not started**.

The owner authorized the master implementation on December 14, 2026. The repository now contains the dedicated stage launcher, frozen-catalog/restoration code, initial Parquet conversion and provenance access, and the complete work order. Production inputs remain in their verified preservation locations.

| Item | Current state |
|---|---|
| Input collection | `first-2025-12`, closed |
| Frozen evidence | `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3` |
| Selected sources | 55; 54 data-bearing; NPPES excluded with evidence |
| Master conversion | Not launched on the droplet |
| Production tables converted / adopted | Not yet measured |
| New spending epoch | `parquet-master-v1`; $0 starting spend |
| Approved limits | $30 per run; $200 across the master project |
| Public release | Not assembled or deposited |

[Launch and monitoring](MASTER.md) · [Implementation verification](docs/master/IMPLEMENTATION_VERIFICATION.md) · [Full master contract](protocols/parquet_master_handoff.md)

## Completed stages

- Collection closeout: December 12, 2026. [Dispositions](collection_records/execution/collection-closeout.json).
- Census: `20261213T174700Z-census-936e0976`, complete with limitations. 55 sources assessed, 120,794 native table/partition records, 245,467 source-qualified fields. These are inventory counts. [Manifest](census/first-2025-12/MANIFEST.json).
- Storage cleanup: `44f47fb56c17eb047092`, complete. All 179,256 inventoried files preserved off-host. [Restoration index](storage/cleanup/44f47fb56c17eb047092/AUDIT.json).

The [previous status](docs/history/pre-master-20261214/STATUS.md) retains the final census and cleanup reporting. Their historical flags do not reopen those tasks.



<!-- substancenet-master:start -->
## Parquet master

State: **running**. Reconciled current native outputs against frozen table identities

[Current operation, coverage, resources and master-stage spending](MASTER_PROGRESS.md)
<!-- substancenet-master:end -->
