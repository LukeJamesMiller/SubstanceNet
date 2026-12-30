# Current runtime

## Parquet master

- Launcher: `~/SubstanceNet/substancenet_master.py`.
- Interpreter: `~/substancenet-runtime/.venv/bin/python`.
- Existing runtime: `~/substancenet-runtime`.
- Frozen-catalog/restoration module: `substancenet_master_catalog.py`.
- Initial conversion/access module: `substancenet_master_data.py`.
- Bulk workspace: `/mnt/substancenet_data/parquet-master/<task-key>`.
- Stage journal: the repository's existing private runtime state, under `parquet-master/`.
- Budget epoch: `parquet-master-v1`; new $200 cumulative master allowance, $30 per run. Historical ledgers stay unchanged.
- Launch, status, stop and explicit new-run instructions: [MASTER.md](MASTER.md).

Use the existing authenticated runtime, its supervisor lock and accounting API. This is a separate master phase, not storage-cleanup or census-closeout mode. No credential values belong in code or reports.

The initial Parquet core targets the already documented PyArrow 20.0.0 environment. Its public access layer requires PyArrow and the Python standard library, without PyTorch. Record any additional source reader dependency when that reader is implemented. Missing dependencies and missing readers are repair work, not permanent data exclusions.

## Completed census

- Current package: `2026-12-census-4`.
- Entry point: `~/substancenet-runtime/substancenet_execution_census.py`.
- Interpreter: `~/substancenet-runtime/.venv/bin/python`.
- Repository: `~/SubstanceNet`.
- Production root: `/mnt/substancenet_data`.
- Snapshot: `first-2025-12`.
- Installation, launch, status, and stop commands: [CENSUS.md](CENSUS.md).

The census shares the existing repository identity, run lock, and cumulative spending ledger. Compatible completed source/artifact receipts survive a runtime update. Do not remove the state directory or recreate the collection to recover a failed census launch.

The launch shell must supply GitHub authentication. Supported token variables are `SUBSTANCENET_RELEASE_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN`, and `GITHUB_API_TOKEN`. `OPENAI_API_KEY` supplies bounded model repairs. Names may appear in documentation; values must not. Credentials exported in one shell may be absent from a new SSH or tmux shell.

The documented Parquet environment is `~/substancenet-parquet/bin/python` with PyArrow 20.0.0. Ordinary standard-library collection programs use `/usr/bin/python3`. Preserve these working environments. Consult a source's current reader requirements before installing anything new.

## Historical collection environments

Earlier browser, temporary PDF-reader, source-specific parsing, and staging commands are preserved in the [pre-census runtime notes](docs/history/pre-census-20261212/RUNTIME_NOTES.md). They are reference material for a concrete reader issue, not a new collection queue. Paths under `/tmp` were temporary and are not guaranteed to remain installed.

`repository-organization-001` was completed on 2026-12-04. The current consolidation archives superseded controls and supplies one census launch path. It does not move source data, collectors, manifests, or runtime entry points.

