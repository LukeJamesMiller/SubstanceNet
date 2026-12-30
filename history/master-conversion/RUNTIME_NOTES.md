# Runtime reference

[AGENTS.md](AGENTS.md) defines the current contract. [MASTER.md](MASTER.md) provides operations and component responsibilities. This file records environment facts, not an additional work order.

## Active master environment

| Item | Established location or setting |
|---|---|
| Repository | `/home/substancenet/SubstanceNet` |
| Observed controller | `next-04.3-native-recovery`; installed package `~/SubstanceNet_Next_Review_04` |
| Owner interface | `~/SubstanceNet/substancenet` |
| Runtime | `/home/substancenet/substancenet-runtime` |
| Supervisor Python | `/home/substancenet/substancenet-runtime/.venv/bin/python` |
| Data Python | `/home/substancenet/substancenet-parquet/bin/python` |
| Bulk workspace | `/mnt/substancenet_data/parquet-master/<task-key>` |
| Private runtime base | `/home/substancenet/.substancenet-runtime/e9ec1268e482f85d` |
| Existing master epoch | `parquet-master-v1` |
| Supervisor at shutdown | `gpt-6.2-astra`, low effort |
| Ordinary repair model | `gpt-6.2-sol`; supervisor may grant task-specific escalation within the same ledger |
| Recorded concurrency before rework | Eight requested conversion workers; three repair-agent ceiling |

Settings describe the recorded installation. They are not evidence of active workers or a requirement to keep an implementation choice forever. Current spending, controls and observed work are reported in [STATUS.md](STATUS.md).

The documented Parquet environment has PyArrow 20.0.0. The access layer uses PyArrow and the Python standard library, without PyTorch. Preserve working environments. Record additional dependencies when a reader actually requires them; consult [requirements-master-data.txt](requirements-master-data.txt).

## Live dependencies

The master inherits `TaskRunner` from `substancenet_census_closeout.py`. Resource sampling imports `memory_limits` and `process_tree_rss` from `substancenet_storage_finish.py`. These files remain live dependencies despite their historical workflow names.

The installed controller and runtime supply authentication, controls, publication, accounting and execution modules outside this repository. Repository changes do not prove installation. The [narrow scope-correction helper](runtime/tools/apply_scope_correction.sh) is staged to apply the corrected controller and source-map code, only on explicit owner direction while stopped. Repository cleanup must preserve these imports and the existing supervisor lock. Do not replace the installed runtime from an obsolete distribution bundle.

The current owner interface uses stage-specific local settings and the current `OVERRIDES.md` settings table. Use `substancenet controls` for effective values, sources and the last application receipt. The older census control utility remains an internal dependency for directions, question answers and credentials; its historical monetary and action settings do not control the master.

## Authentication and private state

Use the established private runtime configuration. Supported GitHub credential environment names are `SUBSTANCENET_RELEASE_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN` and `GITHUB_API_TOKEN`. `OPENAI_API_KEY` supplies model access. A new SSH/tmux shell may not inherit values exported elsewhere. Keep values out of commands, questions, reports and commits.

Resolve actual task paths from the private `parquet-master/latest.json` and task receipt. Reuse conversation/tool receipts, repair results, batch journals, catalog indexes, table manifests and reconciliation records. These private records are not public release contents.

## Completed environments

- [Census reference](CENSUS.md): completed `2026-12-census-4` installation and its retained receipts.
- [Storage cleanup reference](STORAGE_CLEANUP.md): completed task `44f47fb56c17eb047092` and exact restoration records.
- [Pre-census runtime notes](docs/history/pre-census-20261212/RUNTIME_NOTES.md): historical browser and source-specific environments. Temporary `/tmp` paths are not assumed to remain installed.
- [Pre-rework documents](docs/history/pre-autonomy-20261215/README.md): exact earlier instructions and deployment context.

These references support a concrete repair. They do not reopen completed collection, census or cleanup work.
