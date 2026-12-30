# Retained collection and conversion history

This directory is historical evidence, not an active controller workspace.

[master-conversion/](master-conversion/) is the exact Git tree at commit
[`3161cad39e7e9b9e1ace96d50b6f2eb5414ba65b`](https://github.com/LukeJamesMiller/SubstanceNet/tree/3161cad39e7e9b9e1ace96d50b6f2eb5414ba65b), immediately before the native reader was added. It contains the previous project layout, including root conversion modules, access-test evidence, source snapshots, census and storage manifests, original decision records, operational controls, runtime sources/ZIPs, and historical checksums. Git objects are reused without downloading or changing original bytes.

The exact original paths and commit IDs also remain available in two separate branches:

| Reference | Purpose |
| --- | --- |
| [archive/master-conversion-2026-12](https://github.com/LukeJamesMiller/SubstanceNet/tree/archive/master-conversion-2026-12) | Historical root layout before reader changes; pinned runtime source and checksum contract |
| [archive/pre-organization-2026-12-30](https://github.com/LukeJamesMiller/SubstanceNet/tree/archive/pre-organization-2026-12-30) | Exact repository immediately before this reorganization; reversible baseline |

The archived controller contains historical assumptions about root paths and `origin/main`. Do not start or resume it from reorganized main or from the nested snapshot. Any later reactivation requires a separately planned and authorized migration, using the pinned original operational evidence.

## Historical entry points

- [Final assembly and private Drive delivery](master-conversion/runtime/FORMAT_SUPPORT.md#final-assembly-and-private-google-drive-delivery)
- [Saved conversion status](master-conversion/STATUS.md) and [detailed progress](master-conversion/MASTER_PROGRESS.md)
- [Source requirements and fixed source list](master-conversion/protocols/dataset_specification.md)
- [Original questions and rulings](master-conversion/QUESTIONS.md) and [owner directions](master-conversion/OVERRIDES.md)
- [Archived controller contract](master-conversion/AGENTS.md) and [runtime reference](master-conversion/MASTER.md)
- [Runtime snapshot and source checksums](master-conversion/runtime/README.md)
- [Previously archived project history](master-conversion/docs/history/README.md)

The current reader and notebook do not depend on the legacy controller or its runtime. The portable master remains in the owner's private Drive destination.
