# Historical deployment material

These files preserve completed collection, census and storage deployments. They are not the current installation route or active agent policy.

| Directory | Contents |
|---|---|
| [deployment](deployment/) | Versioned census installers and superseded ZIP update bundles previously at the repository root. |
| [runtime_updates](runtime_updates/) | Distribution copies and verification records for earlier runtime versions. |

The moves preserve file contents and Git history. Pinned links to earlier commits still resolve at their original paths. Relative paths inside a historical deployment describe that deployment, not the current master installation.

Use [MASTER.md](../MASTER.md) for the active entry point and component map, [AGENTS.md](../AGENTS.md) for the current contract, and [STATUS.md](../STATUS.md) for the last recorded production state.

The root `substancenet_census_closeout.py` and `substancenet_storage_finish.py` remain active master dependencies. Their names refer to earlier workflows; the master still uses their execution/accounting and resource helpers. They were not replaced by archived distribution copies.
