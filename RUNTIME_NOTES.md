# Current runtime

## Census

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
