# FCC recovery after the current run

Version: `2026-12-execution-6`. Run these commands as `substancenet` on the Droplet, after the current run finishes or reaches its time limit and releases its run lock.

## What changes

The failed source is the June 2017 Form 477 table, `9r8r-g7ut`. Its whole-file connection has repeatedly reset. The updated collector obtains the same selected table through public JSON API pages of up to 50,000 rows. It saves each completed page and resumes at the next page. Ordinary acquisition makes no model calls.

No new token is required. Anonymous requests returned the table's 70,168,830-record count and consecutive pages during verification. The saved API responses retain every selected source field and value and are labeled as an API extraction. Completed native originals, including completed HTTP/2-wrapper downloads, are reused.

## 1. Download the update

```bash
curl --fail --location --retry 3 \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/SubstanceNet_Execution_Update.zip \
  --output ~/SubstanceNet_Execution_Update_v6.zip
```

Proceed only after this command succeeds. The package is on the update branch; no manual merge or `git pull` is needed to install it.

## 2. Extract and install

```bash
python3 -m zipfile -e \
  ~/SubstanceNet_Execution_Update_v6.zip \
  ~/substancenet-execution-update-v6
```

```bash
python3 ~/substancenet-execution-update-v6/install_execution_update.py \
  --runtime ~/substancenet-runtime \
  --repo ~/SubstanceNet
```

The installer requires the agent to be stopped. It retains spending history and completed task receipts and backs up replaced execution modules.

## 3. Activate FCC recovery

```bash
~/substancenet-runtime/.venv/bin/python -B \
  ~/substancenet-runtime/adapters/fcc_paged_pipeline.py prepare \
  --repo ~/SubstanceNet \
  --runtime ~/substancenet-runtime \
  --production-root /mnt/substancenet_data
```

This removes the known old HTTP/2 task overrides and commits that one local configuration change. It makes no source request. Its result lists the removed override IDs; a repeat preparation reports no further change. Custom or unrelated overrides remain intact. Proceed after successful completion.

## 4. Resume

Use the same shell environment as the current run.

```bash
cd ~/substancenet-runtime

.venv/bin/python -u substancenet_run.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 360 \
  --workers 3 \
  --budget-usd 10 \
  --project-budget-usd 650 \
  --resume-incomplete
```

These are the existing six-hour, $10 run and $650 cumulative project caps. Keep any subsequently authorized cap instead if it has changed. Successful work is reused; unfinished FCC tasks become eligible through the new collector revision. No blanket `--retry-failed` or repeated WONDER preparation is required for this upgrade.

## Progress and interruption

The collector reports progress such as:

```text
FCC 9r8r-g7ut: page 1 saved; 50,000/70,168,830 rows (0.1%)
FCC 9r8r-g7ut: page 2 saved; 100,000/70,168,830 rows (0.1%)
```

From another Droplet terminal:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --status
```

A normal run-time interruption leaves completed pages available for the next `--resume-incomplete` launch. The collector retries transient failures of the unfinished request, with backoff and any publisher cooldown. Four consecutive failed attempts for that request produce an explicit hold whose receipt survives restart. An access denial, insufficient disk reserve, or changed source schema produces a specific diagnostic. Such holds leave the saved pages intact; repeated restarts do not erase the failure history.

After all pages and the final count are complete, the pipeline uploads bounded tar bundles through the existing Release credential and registers the acquisition. Registration remains blocked until its acquisition completes. Historical partial whole-file downloads remain separate from the new pages.

## Verification limits

The package includes offline collector, resume, packaging, preparation and runtime regression tests. Tiny live public requests verified the route, field selection, count and consecutive-page behavior, including a request through the new client. No full FCC edition was downloaded during validation, and the Droplet has not been changed from this chat. The detailed results are in [VALIDATION.md](VALIDATION.md).
