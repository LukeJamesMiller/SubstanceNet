# SubstanceNet middle-ground update

Version: `2026-12-execution-10`.

This update groups the existing FCC ranges into five batches per unfinished edition. Five unfinished editions therefore produce 25 download tasks, plus their existing planning, publication and registration tasks.

## Behavior

- A batch handles up to 100 successful response pages per invocation in one Python process. It checkpoints and yields earlier when the existing 512 MB disk-growth allowance would be exceeded.
- Each completed page is still saved immediately. On restart, batches skip completed partitions and resume partial partitions from their saved publisher cursor.
- The immutable partition plans, completed pages and request histories remain compatible with execution-9. Existing downloads are reused.
- Batch membership is fixed. All five batches must finish before the edition is bundled, uploaded and registered. Completed editions retain publication priority and existing cleanup.
- The existing global worker pool, RAM admission checks, disk reserves and publisher retry policy still apply. The requested maximum of 16 workers is a ceiling; the current machine may still admit about six workers.

The change reduces process launches and scheduling work. FCC pacing and retry cooldowns apply to requests, not task IDs. This update retains the existing request ranges and therefore does not reduce the underlying request count or promise shorter publisher backoff.

## Install

Copy the provided `substancenet_middle_ground.py` file to the Droplet home directory. Run the commands as `substancenet`.

Stop the active execution run:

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

The installer reports `2026-12-execution-10`, backs up replaced runtime files and checks the existing run lock. It includes its required runtime source files and needs no download during installation. Credentials, the budget ledger and collection workspaces are preserved.

## Resume collection

Use the terminal environment that already contains the existing credentials:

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
  --no-development \
  --resume-incomplete
```

`--no-development` runs established collection workflows without implementation, repair or coordinator model calls. Automatic worker admission still uses local CPU, memory and disk readings.

Status:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet --status
```

The status will show batch IDs such as `fcc-hicn-aujz-batch-b0001`. Overall task totals include finalizers and registrations, so the total can exceed 25.

## Verification

Python syntax compilation and one offline scheduling/resume check passed. The check covered a 1,700-partition plan becoming 25 download tasks, the pre-seed path, exact membership, finalizer dependencies, saved-page reuse, an interrupted batch, empty terminal responses, completion markers and actual nested file locks. It used a local fake transport and made no publisher requests. No full test suite or live throughput benchmark ran.

## Source inspection

The installer supports `--extract-to DIRECTORY` to unpack all included Python source files and this README without installing them. This is optional and is not needed to resume collection.
