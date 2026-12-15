# Execute the saved census closeout

`substancenet_census_closeout.py` starts a task-only agent using the instructions already saved by `substancenet_census_control.py instruct --file ...`. It does not start the census source/measurement queue, the legacy supervisor, or the checked repair activation loop.

Use the existing runtime interpreter:

```bash
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet_census_closeout.py \
  --repo ~/SubstanceNet
```

No second instruction upload is needed. An explicit file can instead be supplied with `--instructions ~/SubstanceNet_Census_Closeout_Directions.md`.

If the old census still holds the lock and its saved stages are all complete, this launcher requests its cooperative stop and waits for the lock. It preserves completed results. A different active task is reported rather than stopped. The new closeout agent then runs the saved brief directly against the actual checkout and production artifacts.

## What it executes

- Reads the saved task, existing owner controls, private credentials and completed census checkpoint.
- Uses the existing Sol model to inspect actual files, write and execute closeout helpers, correct publication packaging, reconcile questions/reports, and publish explicit files through the installed Git guards.
- Provides the installed runtime on its helper import path. It never sends the work back through the failed repair activation bundles.
- Verifies completed source/measurement evidence, baseline scope, catalog references and the actual commit on remote `main` before accepting completion.
- Publishes final structured status, updates the corresponding local status records, and exits.

Progress is written to the terminal and `census/first-2025-12/CLOSEOUT_PROGRESS.md`. Final reporting also updates the existing `STATUS.md`, `PROGRESS.md`, and `progress.json`.

## Status and control

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet_census_closeout.py --repo ~/SubstanceNet --status
```

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet_census_closeout.py --repo ~/SubstanceNet --stop
```

The existing `substancenet_census_control.py` interface remains available for owner instructions, answers, credentials, spending settings, and pause/run/stop controls. The launcher polls local controls during execution and fetched GitHub controls at startup and publication boundaries. A paused command already running may finish; the next model operation waits.

Interrupted operations retain receipts and are reconciled rather than blindly replayed. Relaunching the same command reuses the unfinished task identity and its spending. A completed task is reverified without another model request.

## Limits and accounting

There is no default elapsed-time limit or lifetime model-call limit. The existing owner settings remain effective, including an explicit call limit or zero allowance if one was saved. Dollar allowances inherit the last saved census settings. If no saved settings exist, the documented defaults are a $20 closeout allowance and the existing $650 project cap. The existing cumulative ledger and unresolved reservations remain intact.

Dollar allowances can be supplied explicitly:

```bash
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet_census_closeout.py --repo ~/SubstanceNet \
  --budget-usd 20 --project-budget-usd 650
```

Optional `--minutes` and `--max-model-calls` apply only when requested (or for the latter, explicitly saved in owner controls). Existing `repair_request_seconds`, `repair_max_output_tokens`, and `repair_max_input_bytes` govern individual requests and context. Long shell operations can select no time cutoff. Command-output tails are limited to 12,000 bytes for the model; full logs remain available. This does not limit files read or processed.

An identical failed tool operation is not replayed when its files, Git state and controls are unchanged. Such a repeat records the exact failure and stops further model spending. This is tied to unchanged evidence, not a fixed retry count. Changed code, inputs or controls permit a new attempt.

The 100 MiB Git blob guard and credential checks remain enabled. No original data, ledger or credential store is reset. A newly uncertain API charge remains pending; the existing accounting rules retain it rather than inventing a charge.

## Verification

Focused tests use temporary Git repositories and fake model responses. They cover task-only execution, saved instructions, budget inheritance and explicit overrides, resumed operations, unchanged failure detection, publication-confirmed completion, completed-task reuse, existing orphan reservations, and final artifact consistency. The production closeout is performed only when this command runs on the Droplet.
