# SubstanceNet

SubstanceNet is a county-level research dataset on substance use in the United States. The `first-2025-12` **collection is closed**. Its 55 selected sources have 15 Complete, 39 Complete with limitations, and one Excluded from first version disposition. These are collection dispositions, not claims that every requested historical observation exists.

The **native-data census is complete**. Its [report](census/first-2025-12/REPORT.md) describes sizes, native structures, coverage, and retained limitations. The current task is **preservation and cleanup of project data on the Droplet**: save local-only material, verify durable copies, publish restoration mappings, and remove redundant local data. The dataset class and base configuration are not yet implemented.

**Start here:** [current status](STATUS.md) · [storage cleanup instructions](STORAGE_CLEANUP.md) · [agent directions](AGENTS.md) · [owner instructions](OVERRIDES.md).

| Location | Purpose |
|---|---|
| [Collection closeout](collection_records/execution/collection-closeout.json) and [source progress](collection_records/PROGRESS.md) | Closed source dispositions and documented limitations. |
| `census/first-2025-12/` | Census progress, report, manifest, and machine-readable catalogs after publication. |
| [Specification](protocols/dataset_specification.md#3-fixed-source-list) | Selected sources and scientific construction requirements. Current owner instructions govern superseded workflow requirements. |
| [Access inventory](access_test/SUMMARY.md) | Historical routes, terms, and access evidence for 61 candidates. |
| [Collectors](collectors/), [snapshots](snapshots/), and [manual evidence](manual/) | Existing programs, retained data manifests, and supplied originals. Approved large assets may be stored in Releases. |
| [Questions and rulings](QUESTIONS.md) | Current owner decision queue and links to all settled rulings. |
| [Runtime notes](RUNTIME_NOTES.md) and [current update](runtime_updates/census_20261212/) | Installed entry point, environment requirements, and census installer. |
| [Run reports](results/) and [history](docs/history/) | Execution evidence and archived controls. |

The four `SubstanceNet_*Update*.zip` / `SubstanceNet_Deferred_Source_Recovery.zip` files at the repository root are historical packages retained at their original paths. They are not the census installer. `snapshots/check-2025-12/` is historical verification evidence, not a required new collection.

