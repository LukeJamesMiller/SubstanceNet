# SubstanceNet execution update

Version: `2026-12-execution-6`

This update replaces the paid coordinator loop for routine work with a deterministic queue. It targets the existing `first-2025-12` snapshot and Droplet layout.

## FCC recovery after the current run

Use [FCC_RECOVERY.md](execution_update/FCC_RECOVERY.md) for the short installation and restart procedure.

The FCC collector now uses checkpointed SODA2 JSON requests for unfinished editions. Public, unauthenticated requests were verified for the failed June 2017 edition, including its 70,168,830-record count and consecutive pages. No new token is required. Each request contains at most 50,000 records and uses the publisher's opaque `:id` order. Completed pages survive interruption; retries affect the unfinished page only. Source JSON fields, values, nulls, omitted fields and identifiers are retained in gzip storage, with provenance and a final count check.

The pipeline publishes unchanged page files in bounded tar bundles and registers a complete API acquisition separately from a whole native CSV. Completed native originals and packages are reused. Known old HTTP/2 overrides are retired by the offline preparation command after the run stops. Dataset selection, earlier successful sources and their publication records stay intact.

Curl transport failures are recognized as transport holds and do not consume model repair packets. Disk-write, memory, size-limit and parser failures retain their own diagnostics. Historical partial whole-file responses remain available; they are not joined to API pages.

## Earlier failed upload and status display correction

This version fixes the confirmed 2021 LEHD publication failure. GitHub retained `ca_od_main_JT00_2021.csv.gz` in `starter` state with a reported size of 90,408,519 bytes and no digest. The prior recovery condition incorrectly required a zero size. The adapter now identifies the incomplete upload by its state, absent digest and exact draft/release/member identity. It records the reported size, confirms that the same asset remains incomplete, then removes that failed upload and retries the saved local original. Completed assets are reused. An asset that finishes while being checked is reused rather than removed. Existing recovery journals and retry limits remain valid.

The human-readable terminal status, public `STATUS.md` and local workflow status now retain the final error instead of the first lines of a long progress tail. Failed task summaries include the exit code and the task log path. JSON status retains its full existing fields.

The execution-5 correction advanced the Release preparation revision. Its failed 2021 preparation and dependent registration became eligible after installation and restart; existing data, parse receipts and successful uploads were reused. Execution-6 additionally advances the FCC preparation revision for paginated recovery. No blanket retry flag, new credential or spending reset is needed.

The current run may finish before this update is installed; the installer requires its run lock to be released. After installing execution-6, run FCC preparation once as described below. WONDER preparation need not be repeated if it previously succeeded.

## Earlier timeout and transport recovery update

This version addresses the reported D77 monthly timeout and its shared recovery hold. Offline preparation resolves a recorded terminal timeout against the original query before replacing unfinished monthly requests with smaller windows. The combined drug/alcohol series uses one month per request; the other approved drug and suicide series use at most two months. Years, outcomes, fields, suppression settings and successful originals are preserved. The completed annual 2017 collection is reused.

The preparation command makes one local commit containing only `collection_records/wonder/job-plan.json`. It performs no CDC request, data download, model call or Git push. It refuses to run while the supervisor or WONDER collector holds its lock. A private journal allows preparation to resume if interrupted between saving and committing the plan.

Each exact query has at most two eligible timeout attempts across restarts. A terminal timeout is recorded before its active claim is cleared; saved receipts and partial bytes remain. An exhausted or rejected query stays incomplete while later independent queries can proceed. Access denials, conflicting completed evidence and unrecognized attempts retain a diagnostic hold. Publisher pacing and 429 cooldowns remain in effect. Query fingerprints prevent a queued task from silently using a changed date window.

More monthly tasks mean smaller requests covering the same observations. The pending D77 plan changes from 10 monthly requests to 60 when all original monthly windows are still unfinished; already completed queries are protected.

GitHub metadata reads retry transient failures with 5-, 15- and 30-second backoff. A failed Release creation, upload or publication is reconciled against GitHub before another mutation. An accepted upload is reused even when its response was lost. An incomplete `starter` asset without a digest in the intended draft can be recorded, removed and replaced once, including when GitHub reports a nonzero size. Completed assets and assets whose identity or metadata changes are preserved. GitHub documents failed `starter` artifacts after upload HTTP 502 responses. Repeated service failure leaves a publication error with the completed local work intact.

The FBI adapter now distinguishes accepted robots responses, a denial at the shared broker, and a denial for one object. It reclassifies an old global hold from its saved receipts. One failed signed object link can be refreshed through the existing official broker within the original acquisition attempt limit. A persistent object denial holds that object; an actual shared broker denial retains its shared hold. The posted Tennessee error alone does not identify which case occurred.

The California encoding failure is handled during ordinary CSV parsing. Valid UTF-8 cells are unchanged. An invalid projected cell uses a strict reversible CP1252 fallback, recorded as a fallback rather than a declared source encoding. Undecodable bytes in unused columns do not abort the useful records. Undefined fallback bytes produce a specific member/row/field diagnostic. No additional archive scan is required and original ZIP bytes remain unchanged.

The earlier full-export FCC recovery permitted five lifetime transfer attempts, counting saved failures, with a 180-second socket idle timeout and persistent cooldowns. Those retries did not resolve the repeated connection resets. Execution-6 uses the paginated recovery described above for unfinished editions and retains completed transfers for reuse.

## Earlier API and source recovery fixes

This version fixes the observed API 400 on `input[2].async_` and the D77 2017 export rejected for a literal `Missing` death value.

- Tool-call response items use the SDK's public API-name serialization. `async_` becomes `async`; null/unset fields are omitted and reasoning/tool-call identifiers are preserved. Offline regression tests exercise the actual SDK and second HTTP request through a local test transport.
- A request-format HTTP 400 pauses further model calls for that run. Independent deterministic work continues without consuming another repair packet for the same runtime fault.
- Prior development and repair attempts blocked specifically by the old `async_` serialization failure receive one automatic upgrade retry. Their earlier records and spending history are preserved. Unrelated failures are not reopened by this migration.
- D77 accepts and preserves the source marker `Missing` as unavailable, separately from `Suppressed` and released zero. The saved failed export is revalidated locally; successful recovery retains its original bytes, original receipt/error evidence and publisher pacing, then registers the recovered success.
- An unresolved WONDER attempt is reported as a shared recovery hold, not a fresh paid repair cause for each dependent query. A primary validation failure remains eligible for a bounded repair.
- New GitHub Releases target a commit read from GitHub's `main` reference. They no longer target a local checkpoint that may still be queued for publication. Existing drafts and uploaded assets are reused. An `already_exists` response triggers one targeted reconciliation; other validation errors retain their field/code details in the task error and `release-api-last-error.json` without exposing credentials.
- FBI archives no longer require a README or one fixed container name. Native drug observations survive missing or ambiguous reference context, with explicit flags and nullable derived fields. No candidate join is guessed and no observation is multiplied. The original native cells and ZIP remain unchanged. Existing complete derivatives are reused.
- ACS 2017–2020 sequence readers open the state ZIPs inside the national TAR/ZIP. They retain separate estimate and margin members and nested member provenance. Stored state ZIPs are accessed through bounded byte views; directory profiling does not rescan their full payloads.
- Earlier full-export FCC recovery preserved failed gzip transfers before bounded fresh GET attempts. Execution-6 replaces unfinished whole-file collection with checkpointed API pages; completed native transfers remain reusable.

The reported GitHub 422 messages did not retain their response bodies, so they do not establish the exact cause of every rejected request. The unpublished-local-commit defect is corrected and subsequent API failures report the actual validation field/code. No live Release operation was performed to test the update.

No blanket `--retry-development`, `--retry-failed`, control-file deletion or spending reset is needed for these corrections. Use the normal stop, install and restart sequence below.

## Earlier execution and parser fixes

This version fixes the WONDER monthly parser and starts bounded repairs during execution instead of waiting for the entire queue to finish.

- Monthly population, rate and confidence-interval fields preserve both `Not Applicable` and `Not Available`. Death counts, zero counts and suppression markers remain unchanged.
- The earlier execution-2 update changed the WONDER monthly parser revision. This update also changes corrected source preparation revisions. Registered outputs remain excluded from collection, and completed private parsing/transfer receipts are reused. A blanket `--retry-failed` is not required.
- New failures and saved failures are considered before further queued work launches. A repair starts when no repository-writing command is active. Already-running private downloads/processes continue; new dispatch and repository registration wait for the bounded repair callback.
- Shared failures are grouped. At most three repair packets run per launch, with at most twelve model calls each, within the existing total call and spending limits. Unchanged failure causes are recorded across launches and are not repeatedly billed. Access denials and publisher cooldowns remain recorded holds.
- A successful repair must yield a tested, committed change to an executable command definition. Only corrected failed or unstarted tasks are rescheduled. Active and successful task definitions remain unchanged.

To update an already-running execution runtime, request a stop from another Droplet terminal:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_run.py \
  --repo ~/SubstanceNet \
  --stop
```

Wait for the running terminal to return to its prompt, then use the installation commands below. The installer checks the shared run lock. This update does not change the running process until it is stopped, installed and restarted.

## Install on the Droplet

Run these commands at a prompt beginning with `substancenet@substancenet-agent`. A DigitalOcean browser console and an SSH terminal both operate on the same Droplet. Use the `substancenet` account. Do not run `su - substancenet` when already logged in as that account.

If the old supervisor is running, press **Ctrl+C in its terminal** and wait for the prompt. The installer uses the same supervisor lock and refuses to install during a run.

### 1. Download

```bash
curl --fail --location \
  https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/execution-update-20261210/runtime_updates/execution_20261210/SubstanceNet_Execution_Update.zip \
  --output ~/SubstanceNet_Execution_Update.zip
```

The package is on the update branch. Merging that branch is not necessary to install it.

### 2. Extract

```bash
python3 -m zipfile -e \
  ~/SubstanceNet_Execution_Update.zip \
  ~/substancenet-execution-update-v6
```

### 3. Install alongside the current runtime

```bash
python3 ~/substancenet-execution-update-v6/install_execution_update.py \
  --runtime ~/substancenet-runtime \
  --repo ~/SubstanceNet
```

The installer validates and compiles the package. It preserves the old supervisor, its local patches, the environment, the repository, and the spending ledger. Replacements of the new execution modules receive local backups. It does not require an exact hash of the old supervisor.

### 4. Prepare FCC recovery

```bash
~/substancenet-runtime/.venv/bin/python -B \
  ~/substancenet-runtime/adapters/fcc_paged_pipeline.py prepare \
  --repo ~/SubstanceNet \
  --runtime ~/substancenet-runtime \
  --production-root /mnt/substancenet_data
```

This is an offline change to the known FCC task overrides. It requires the run to be stopped and preserves unrelated repository changes. It does not start data downloads.

### 4a. Prepare the smaller D77 monthly requests only if not already prepared

Skip this step when upgrading from execution-4 if its preparation command succeeded.

```bash
~/wonder-browser/bin/python -B \
  ~/substancenet-runtime/adapters/wonder_d77_pipeline.py prepare \
  --repo ~/SubstanceNet
```

Run this after stopping the agent and installing the update. It preserves completed annual and monthly work and resolves eligible saved terminal timeouts locally. A repeat preparation is a no-op. If it reports a specific held receipt, retain that diagnostic; do not remove the control file.

### 5. Start the new entry point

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

**Use `substancenet_run.py`.** Launching `substancenet_supervisor.py` still starts the old coordinator implementation.

This allows six hours of execution, three deterministic commands, and up to $10 of estimated model use for implementation and repairs. The project cap remains $650 and includes past recorded spending. Change that number only if changing the cumulative cap is intended. Data collection and processing do not consume the model budget. A model-budget stop does not cancel otherwise runnable deterministic work.

Use the existing environment. The update reuses `SUBSTANCENET_RELEASE_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN`, or `GITHUB_API_TOKEN`; no newly issued token is required. `OPENAI_API_KEY` is needed only for optional implementation or repair work.

## Execution changes

| Work | New behavior |
|---|---|
| Scheduling and waiting | Python advances the queue; no model calls. |
| Successful batches | Register and continue automatically. |
| Validation | Schema, identifiers, counts, units, flags and provenance. No byte reconstruction or exhaustive cell comparisons. |
| Models | Bounded direct Sol implementation/debugging; no Astra coordinator. |
| Publication | Scoped commits, pushes after ten integration checkpoints, and a final flush. |
| Failure | Bounded repair is triggered during execution; existing private work continues and unchanged failures stay held. Push failure does not repeat processing. |
| Restart | Durable receipts skip successful work. |
| Storage | Recorded redundant copies are removed after confirmed publication. |

A later checkpoint also flushes after ten minutes. Failed pushes have a retry cooldown. Previously registered data are not repeatedly downloaded or rehashed for audit.

## Included collection workflows

| Source | Work |
|---|---|
| WONDER | Remaining monthly parsing and approved D77 exports for 2017, with actual agreement capture, existing browser lock and cooldown. |
| CMS | Remaining inventoried native CSVs, reuse of matching private transfers, ordinary profiles and Release publication. |
| FBI | Remaining approved incident archives and scientifically relevant drug records, preserving units, agencies and reporting flags. |
| ACS | Twenty-one originals for missing 2017–2023 editions and native county readers. Reuse completed 2016 and 2024 work. |
| FCC | Approved historical Form 477 inventory through complete native originals or checkpointed public API pages; representations remain explicit. No BDC substitution. |
| LEHD | Remaining originals and county flows, reusing existing native Parquet. Keep all six job types separate and retain source-vintage counties. |

The final-collection override closes exhausted historical investigations with limitations when its instruction and existing evidence are present. Row 26 is recorded as excluded from the first version, not collected. Remaining enumerated HRSA shortage-area targets receive a bounded implementation task. Accessible missing observations remain unfinished work.

## Model work and construction

The default is at most 40 model calls per manually launched run, also bounded by spending. All implementation and repair packets share that allowance and the original run deadline. Individual work packets have smaller limits. Sol must produce code or a plan and pass a focused offline test. Incomplete edits are preserved privately and pre-attempt source is restored. Unchanged failed packets are not repeatedly billed on every launch. The terminal and `--status` report whether repairs are available, active, disabled, held or exhausted.

Construction begins against the available snapshot. Its handoff must name tested files containing the `SubstanceNet` class; a note alone does not count. Scientific choices remain explicit parameters. This package does not claim the full dataset class is already complete.

## Status, stop and resume

From another terminal on the Droplet:

```bash
cd ~/substancenet-runtime
.venv/bin/python substancenet_run.py --repo ~/SubstanceNet --status
```

To stop the new runtime:

```bash
cd ~/substancenet-runtime
.venv/bin/python substancenet_run.py --repo ~/SubstanceNet --stop
```

Ctrl+C in its running terminal also stops it. The stop command does not signal the legacy supervisor. Resume using installation step 5. Successful tasks are skipped. `--retry-failed` explicitly retries failed deterministic commands; it does not remove publisher cooldowns or pending WONDER claims.

`STATUS.md` becomes a compact current report. Previous contents are archived once under `docs/history/`. Source coverage remains in `collection_records/PROGRESS.md`; full details remain in `results/` and private runtime records. Default `--status` is a short live report; `--console-format json` returns machine-readable details.

For established workflows with zero model requests, append `--no-development --budget-usd 0` to the launch command.

For one bounded implementation instruction, append a task such as:

```bash
--task "Consolidate the collection documentation and update its links."
```

That invocation then executes the queue. Owner rulings remain in `OVERRIDES.md` and `QUESTIONS.md`; the worker does not rewrite those controls.

`--plan-only` builds the local queue without model calls, source requests or publication. It may create plan/workspace directories. `--no-git-push` suppresses only Git pushes; source Release uploads remain enabled. Use `--plan-only` to execute nothing.

## Repairs and validation

Built-in task repairs use new repository-local scripts and a committed `execution/task_overrides.json`. Existing code used by active commands must not be edited during repair. An override can replace a failed or unstarted task's argument list, revision and timeout while retaining its stable ID, dependencies, locks and outputs. An override recorded for an active sibling is deferred until that command ends; a successful command is retained. A pending Git push does not prevent use of a locally committed correction. Additional workflows belong in committed `execution/plans/*.json`. An explicit `--plan PATH` can supply an operator-selected local plan.

Tests use temporary Git repositories and ledgers, fixture data, mocked API responses and virtual browser pages. The source tests use PyArrow 20. No paid API probe, live CDC query, bulk publisher transfer or Droplet installation was performed. Live source changes can still cause a schema or access failure; the runtime records it and continues independent work.

The standalone offline check is:

```bash
~/substancenet-parquet/bin/python -m unittest discover \
  -s ~/substancenet-execution-update-v6/tests -v
```

This check requires no API credentials. The bundled budget fixture is for isolated tests and is never installed over the live budget module.

GitHub behavior references: [Release asset uploads and empty starter assets](https://docs.github.com/en/rest/releases/assets#upload-a-release-asset), [REST API retry and pacing practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api).
