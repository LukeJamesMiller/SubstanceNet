# SubstanceNet FCC timeout recovery

Version: `2026-12-execution-11`.

This update resumes saved FCC timeout failures and restores automatic repair eligibility. The existing five batches per unfinished edition remain unchanged: five editions produce 25 download tasks, plus planning, publication and registration.

## Changes

- FCC requests use a 600-second socket timeout.
- Saved attempts left as `started` by an earlier process are recorded as interrupted.
- A request exhausted by timeouts receives one additional window of at most four attempts. Its five-minute cooldown is measured from the last attempt; an already elapsed interval is not restarted.
- Completed pages, partial partition checkpoints and the full request history are retained. Collection resumes at the unfinished request.
- Repeated timeouts after that recovery window become eligible for automatic model repair within the existing budget, call limits and API availability.
- Status lists failures first and includes the exception, exit code and log path.

Batch limits remain 100 responses per invocation and the existing 512 MB disk-growth allowance. Worker admission, publisher pacing, HTTP cooldowns, publication and registration remain in effect.

## Download, stop and install

Run as `substancenet` on the Droplet:

```bash
curl --fail --location --retry 3 \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/substancenet_middle_ground.py \
  --output ~/substancenet_middle_ground.py
```

After the download succeeds, stop the active run:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --stop
```

Wait for the running terminal to return to its shell prompt. Then install:

```bash
python3 ~/substancenet_middle_ground.py \
  --runtime ~/substancenet-runtime \
  --repo ~/SubstanceNet
```

The installer must report `2026-12-execution-11`. It checks the run lock and backs up replaced runtime files. Credentials, spending history and collection workspaces are retained. No merge, repository pull or separate FCC preparation command is needed for this update.

## Resume

Use the shell environment containing the existing credentials:

```bash
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 360 \
  --workers auto \
  --max-workers 16 \
  --budget-usd 10 \
  --project-budget-usd 650 \
  --retry-failed \
  --resume-incomplete
```

This requeues failed deterministic tasks and resumes interrupted work. Development and repair calls remain enabled within the existing $10 run and $650 cumulative project caps. The 16-worker setting remains a ceiling; actual concurrency depends on available memory and disk capacity.

## Status

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --status
```

Failures appear before running tasks, with their diagnostic, exit code and log path. Batch IDs retain the form `fcc-hicn-aujz-batch-b0001`.

## Verification

All 23 Python source files passed syntax compilation. One focused offline timeout-recovery check passed. It covered saved attempts, bounded recovery, page and cooldown retention, repair eligibility, and failure visibility. No live publisher request, model call, full suite or production throughput benchmark ran. See `execution_update/VALIDATION.md`.
