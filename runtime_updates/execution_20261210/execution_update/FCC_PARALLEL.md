# Small FCC jobs and automatic workers

Version: `2026-12-execution-9`.

## 1. Stop the current run

In another terminal on the Droplet, logged in as `substancenet`:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --stop
```

Wait for the running terminal to return to its shell prompt. Completed pages and upload receipts are retained. The current unfinished response can be interrupted. The installer checks the shared run lock.

## 2. Download

```bash
curl -fL \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/SubstanceNet_Execution_Update.zip \
  -o ~/SubstanceNet_Execution_Update_v9.zip
```

Continue only after the download succeeds.

## 3. Extract and install

```bash
python3 -m zipfile -e \
  ~/SubstanceNet_Execution_Update_v9.zip \
  ~/substancenet-execution-update-v9
```

```bash
python3 ~/substancenet-execution-update-v9/install_execution_update.py \
  --runtime ~/substancenet-runtime \
  --repo ~/SubstanceNet
```

The installer should report `2026-12-execution-9` and its backup location. Existing execution-6, execution-7 and execution-8 installations upgrade directly. The running update requires no new environment variable, Git pull or repeated FCC preparation.

## 4. Resume

Use the terminal environment that already has the existing credentials:

```bash
cd ~/substancenet-runtime

.venv/bin/python -u substancenet_run.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 360 \
  --workers auto \
  --max-workers 16 \
  --budget-usd 10 \
  --project-budget-usd 650 \
  --resume-incomplete
```

The API allowances remain $10 per run and $650 cumulative. The worker ceiling becomes 16; automatic capacity checks and coordinator advice determine the actual active count. The same ceiling covers downloads, bundling and uploads. There are no nested worker pools.

## Expected behavior

The first phase displays `Plan small download jobs for FCC ...`. It reads publisher metadata and aggregate bounds, adopts existing page receipts, and saves the remaining ranges. It does not download the old prefix again. A failed planning job blocks only that edition.

The next phase displays separate partition jobs, such as:

```text
Download FCC hicn-aujz p0001: logrecno >= 0 AND logrecno < 200000
Download FCC hicn-aujz p0002: logrecno >= 200000 AND logrecno < 400000
```

These are illustrative ranges; the saved publisher bounds determine the actual jobs. Several workers can process one edition simultaneously. A normal 200,000-wide range ends within four data pages plus an exhaustion request. A longer partition yields after five responses and resumes from its own cursor when selected again.

A complete edition moves to bundling/upload, then registration. Those ready tasks have priority over another download slice. Other workers continue downloading. Existing publication and cleanup operate as each edition completes.

Task totals now include range jobs, edition finalizers and registrations. A larger task count means finer scheduling; the source selection is unchanged.

## Resource limits

| Check | Behavior |
|---|---|
| Global workers | `--max-workers 16` is a ceiling. All task processes share it. |
| CPU/RAM | Current admission policy and live memory readings still apply. Existing active work drains if the selected target decreases. |
| New page storage | Each active five-response slice reserves 512 MB. Completed pages are already reflected in filesystem free space. |
| Edition packaging | Finalizers retain a separate 12 GB reservation; a shared page ledger also protects room for bundles. |
| Disk floor | Keep the configured 5 GB production reserve and 1 GB repository/state reserve. |
| FCC pacing | Request starts are spaced per edition. Publisher cooldowns are shared, without holding network transfers under a global lock. |

## Status

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --status
```

The status reports the actual active count, worker target, queued jobs and any capacity hold. Partition yields are checkpoints, not failures. No full dataset rescan or routine model call is needed to advance the queue.
