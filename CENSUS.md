# Run and resume the SubstanceNet census

The collection is closed. This runtime inventories and profiles the retained `first-2025-12` data, builds metadata catalogs, and prepares the construction assessment. It reuses compatible source and artifact receipts.

Current release: **2026-12-census-4**.

## Install the current update

Wait for an active SubstanceNet run to return to its shell prompt. Install from the same shell or tmux session that will launch the census. The installer uses the shared run lock and preserves existing runtime backups and census state.

Download the current installer:

```bash
curl --fail --location --retry 3 \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/runtime_updates/census_20261212/substancenet_census_update.py \
  --output ~/substancenet_census_update.py
```

After the download succeeds:

```bash
python3 ~/substancenet_census_update.py \
  --runtime ~/substancenet-runtime \
  --repo ~/SubstanceNet
```

This update requires the existing execution runtime on this Droplet. The installed manifest identifies the package version and file hashes. Do not install the historical ZIP packages at the repository root for this census.

## Authentication

The launch shell must have the existing authenticated Git setup or a GitHub token exported as `SUBSTANCENET_RELEASE_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN`, or `GITHUB_API_TOKEN`. Reuse a valid token with repository write access. Do not create a separate token solely for this runtime.

Only when the token is missing from the launch shell, enter it privately:

```bash
read -r -s -p "GitHub token: " SUBSTANCENET_RELEASE_TOKEN
printf '\n'
export SUBSTANCENET_RELEASE_TOKEN
```

Input is hidden. Start the census in that same shell. A new SSH or tmux shell may not inherit the export. Do not paste the token into GitHub, chat, `OVERRIDES.md`, or a command argument.

Bounded model repairs use the existing `OPENAI_API_KEY` from that shell. If it is absent, deterministic work can still run, but model repairs are unavailable and the status must say so. Supply an existing key privately when repair assistance is needed; a new key is not required solely because the runtime changed.

To enable the repair agent when its key is not already available:

```bash
if [ -z "${OPENAI_API_KEY:-}" ]; then
  read -r -s -p "OpenAI API key for reader repairs: " OPENAI_API_KEY
  printf '\n'
fi
export OPENAI_API_KEY
```

This uses an existing key. It does not create a new account, key, or spending allowance.

## Launch or resume

```bash
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 0
```

`--minutes 0` processes the finite census queue without an overall time cutoff. The runtime still enforces its resource and repair allowances. Use the same snapshot and production root when resuming. Do not delete checkpoints or reinitialize the spending ledger.

The default model-repair allowance is $10 for the run, within the existing $650 cumulative project ceiling, with at most 40 model calls and three repair packets. Current command arguments are authoritative. Routine census work and progress reporting use no model calls.

## Status and stop

Read local status from another shell:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --status
```

Request an orderly stop:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --stop
```

Completed receipts remain available. Restart with the launch command to resume. Do not launch concurrent SubstanceNet supervisors; they share the same lock.

## What completion means

| Stage | Work |
|---|---|
| A | Acquisition and retained-artifact inventory. |
| B | Native tables, fields, and observed coverage. |
| C | Relationships and the metadata checkpoint. |
| D | Source contributions. |
| E | Master-data and storage estimates. |
| F | Future snapshots and cleanup proposal. |

The terminal and GitHub report current work, completed and total sources, stage completion, active workers, issues, read/model allowances, and publication state. A retained checkpoint displayed during preparation has not yet been revalidated for the new launch.

Published outputs are written under `census/first-2025-12/`: `PROGRESS.md`, `progress.json`, `REPORT.md`, `MANIFEST.json`, and catalog shards. `STATUS.md` links the live report. A local completion or commit does not establish GitHub publication; use the recorded confirmed publication state. Documented source limitations may yield `complete_with_limitations`. Technical failures must remain visible.

The census does not restart collection, compare historical revisions, or delete retained source data. Dataset class construction follows its findings under the existing owner authorization.

## Corrections in this release

- Git authentication metadata no longer enters the legacy scanner as a credential value. Literal environment-variable names remain valid documentation; actual credential values remain rejected.
- Authentication reports identify the selected route and distinguish configuration from a passed push preflight.
- Native profiling uses the existing Parquet virtual environment, including when both environments link to the same Python binary. Only old profiles carrying the specific unavailable-reader limitation are refreshed; unrelated successful receipts remain reusable.
- Representation-probe subprocesses handle admitted large CSV fields and the existing Latin-1 encoding annotation.
- Repository synchronization accommodates the first generated census status block while retaining unrelated local files, local history, and remote control updates.

Focused offline checks cover these corrections, actual override/development/publication integration, all six census stages, completed-receipt reuse, source-failure isolation, and the actual status-document cleanup. Publication checks use a local test remote; real GitHub access is established by the launch preflight. The update itself is not evidence that the production census has completed.
