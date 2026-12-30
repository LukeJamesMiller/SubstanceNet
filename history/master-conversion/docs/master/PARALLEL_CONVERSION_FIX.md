# Parallel conversion correction

## Cause and change

The original supervisor reported `max_workers` but did not schedule conversion workers. The production batch called `build_table()` in a sequential loop. It also rewrote the entire shared table manifest after each completed table.

The corrected batch uses persistent processes and bounded groups of tables from the same archive. The agent selects the desired worker count under the configured ceiling, currently eight. CPU core count does not cap process count. Live memory and disk measurements determine admission; reports identify requested, configured, admitted and active workers and the reason for any reduction.

One coordinator owns batch journals, provenance commits and the shared manifest. Workers emit durable completion receipts and independent table output. The coordinator commits table metadata individually and checkpoints the shared index in bounded groups. Content locks and cache indexes allow workers to reuse the same restored original without duplicate restoration or verification reads.

## Existing work and accounting

Existing validated batch receipts are imported into the resumable journal. Completed output that was written before its registry commit is recovered from its durable receipt. Reader fingerprints distinguish parsing/identity code from scheduling code; the exact previous production implementation is explicitly recognized when its reader semantics and dependencies match. Other historical implementation metadata is retained with the validated receipt, without inventing compatibility or repeating payload scans.

The update preserves the current run identity, accounting epoch and accumulated spending. Limits remain $30 per run and $200 for the master project. No deployment command uses `--new-run`.

`_ready/`, `READY.json`, materialization caches and coordinator state are private processing records. They are excluded from the public dataset package; the committed data/provenance interface remains the release input.

## Activation

The original running Python process must be restarted to use the new scheduler. The bootstrap helper requests an orderly stop, waits for the real shared supervisor lock, fast-forwards the checkout and resumes the stopped task's exact snapshot, evidence revision and data root. It preserves unrelated local edits and refuses a conflicting checkout update.

```bash
git -C ~/SubstanceNet fetch origin main
git -C ~/SubstanceNet show origin/main:substancenet_master_resume_parallel.py | \
  ~/substancenet-runtime/.venv/bin/python - --repo ~/SubstanceNet
```

The agent can change its requested count through `set_workers`; `--workers N` supplies an explicit launch target within the ceiling. The coordinator reads live controls during the batch. The supervisor rejects missing or stale bulk-progress reporting and sustained unexplained serial execution when runnable work and admitted capacity remain.

## Verification

All 24 focused parallel-conversion checks passed in 9.917 seconds. The existing six reader checks and six catalog checks also passed during component verification.

Focused checks cover actual concurrent conversions, shared-cache coordination, deferred commits, recovery after interruption, preservation of completed outputs, live worker controls, and the stop/update/resume path. The checks use local temporary inputs and repositories; they do not launch a second production build or reset production accounting.

The integrated checks ran with Python 3.12 and PyArrow 20.0.0. Observed results include two conversion processes active together while the admission fixture reports one CPU, reuse of persistent worker PIDs across tables, zero spawned workers on a completed-batch resume, one source read for simultaneous restoration requests, and no surviving worker processes after SIGTERM. Exact pre-update registered and orphaned table outputs were also resumed while payload hashing and conversion were forbidden.

```bash
python -m unittest discover -s checks -p 'test_master_parallel_*.py' -v
```

The production droplet's active worker count is a separate operational observation. A published code commit alone does not establish that the running process has loaded the update.
