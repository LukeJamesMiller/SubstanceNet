# Automatic workers and parallel FCC collection

Version: `2026-12-execution-8`.

## What changes

- Automatic mode selects a worker target from CPU capacity, available RAM, free disk space and independent ready tasks. The coordinator can adjust that target within the measured limits.
- Independent FCC editions and uploads to different GitHub Releases run concurrently. The same release remains protected against competing writers. Git registration remains serialized because it edits one checkout.
- Completed FCC pages, archives, uploads and successful task receipts are reused. Each edition continues its saved pagination cursor.
- The FCC task deadline is 24 hours; the overall run still obeys `--minutes` and stop requests.
- Heartbeats and status show worker occupancy, the selected target, coordination decisions and reasons for idle slots.
- Shared publisher cooldowns and per-release pacing remain effective. Independent transfers do not hold a shared network lock.

The update checks space before Git synchronization and before launching more collection work. A known full root filesystem holds new work even when the separate data volume has room. It does not delete files or change scientific source selection.

## 1. Stop the running agent

Run this as `substancenet` in another terminal on the Droplet:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --stop
```

Wait for the running terminal to return to its shell prompt. Completed pages and upload receipts remain available for resume. The current incomplete page or upload can be interrupted. The installer checks the shared run lock and cannot install over an active run.

## 2. Download and extract execution-8

```bash
curl -fL \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/SubstanceNet_Execution_Update.zip \
  -o ~/SubstanceNet_Execution_Update_v8.zip
```

After the download succeeds:

```bash
python3 -m zipfile -e \
  ~/SubstanceNet_Execution_Update_v8.zip \
  ~/substancenet-execution-update-v8
```

## 3. Install

```bash
python3 ~/substancenet-execution-update-v8/install_execution_update.py \
  --runtime ~/substancenet-runtime \
  --repo ~/SubstanceNet
```

The installer reports `2026-12-execution-8` and the backup directory. Upgrading from execution-6 or execution-7 needs no Git pull, new environment variable or repeated FCC preparation. Existing runtime configuration, spending records and completed-task receipts remain in use.

Only when upgrading directly from the older whole-export FCC runtime, run the existing offline preparation once after installation:

```bash
~/substancenet-runtime/.venv/bin/python -B \
  ~/substancenet-runtime/adapters/fcc_paged_pipeline.py prepare \
  --repo ~/SubstanceNet \
  --runtime ~/substancenet-runtime \
  --production-root /mnt/substancenet_data
```

## 4. Resume with automatic worker sizing

Use the same terminal environment that already contains the existing credentials:

```bash
cd ~/substancenet-runtime

.venv/bin/python -u substancenet_run.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 360 \
  --workers auto \
  --max-workers 8 \
  --budget-usd 10 \
  --project-budget-usd 650 \
  --resume-incomplete
```

This retains the six-hour run, $10 run allowance and $650 cumulative project cap. Coordination, implementation and repairs share those model limits. The deterministic collection commands do not incur model charges merely by running.

`auto` is the default worker setting. `--max-workers` accepts 1–16 and limits the automatic target. A numeric setting such as `--workers 3` gives a manual ceiling, still subject to resource admission checks. Raising a ceiling does not force work to start when its requirements cannot fit.

## How the worker count is chosen

The scheduler measures CPU affinity/cgroup limits, live available RAM and free bytes on the production, repository and state filesystems. It reevaluates capacity during execution and can increase the target when resources become available. If the target decreases, existing tasks finish; subsequent launches wait for capacity.

| Resource | Admission rule |
|---|---|
| Production disk | Existing task reservations plus the configured `--reserve-gb` floor; the default floor is 5 decimal GB. |
| Repository/state disk | Keep 1 decimal GB free on each distinct filesystem. A shared filesystem uses the greater applicable floor, without counting the same floor twice. |
| CPU | Up to two I/O workers per effective CPU, bounded by the user ceiling and ready tasks. |
| RAM | Preserve headroom and reserve estimated memory for new tasks and unallocated growth of active tasks. Observed active RSS is credited to avoid reserving its current allocation twice. |
| Task dependencies/resources | Start only ready tasks whose shared resource locks are available. |

The memory estimates are 1 GiB for FCC, ACS and FBI commands; 2 GiB for LEHD; 512 MiB for general commands; and 256 MiB for checkout tasks. They are admission estimates, not measured peak-memory guarantees. Effective total RAM is also checked. Missing capacity measurements produce an explained one-worker fallback.

Each FCC task retains its 12 decimal GB workspace reservation. Initial admission needs at least 41 GB for three simultaneous FCC tasks, 53 GB for four, or 77 GB for six, including the shared 5 GB production reserve. Other active workflows also consume reservations. A temporarily held large task does not prevent a later smaller task from starting when it fits.

## Coordinator reviews and spending

Automatic mode can request a compact worker-sizing review at startup and after relevant capacity or workload changes. Reviews are at least five minutes apart and limited to twelve per run. The coordinator receives a compact numerical summary; it does not inspect source payloads or receive the complete execution log to choose a worker count.

These calls share the default 40-call run allowance and the existing spending ledger with development and repairs. They cannot override measured capacity, task locks, publisher cooldowns or the user ceiling. If credentials, API access or the model allowance are unavailable, local resource-based scheduling continues. `--budget-usd 0` disables model calls while retaining deterministic capacity checks.

## What to expect

Different FCC dataset IDs should produce interleaved page-progress messages while independent editions are ready and fit the measured limits. Each resumes its own completed-page count. Status explains whether an idle slot reflects dependencies, a shared resource, storage, RAM or the selected worker target.

Each edition still uses one sequential cursor. When only one such stream remains, it uses one worker. Completion for an edition includes acquisition, packaging, Release publication and repository registration.

Read status from another terminal:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --status
```

The concise validation summary is included in `TEST_RESULTS.txt`; detailed test logs are excluded from the distribution. Publishing this package does not install it on the Droplet or perform live FCC collection.
