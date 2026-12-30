# Run and direct the SubstanceNet census

**Completed:** the census and final closeout are published. These launch instructions describe the completed census runtime. For the current owner-authorized preservation and cleanup task, use [STORAGE_CLEANUP.md](STORAGE_CLEANUP.md); do not restart the census queue.

Current runtime: **2026-12-census-12**.

## Required result

Produce a complete accounting of the closed `first-2025-12` collection: acquired products and artifacts; native tables, fields, data types, identifiers, units and grain; temporal coverage, frequency, pooled periods and vintages; conditional relationships; source contributions; storage and master-representation estimates; and future-snapshot and preservation proposals. Not applicable: outside current census scope. The owner clarified this census does not build on the earlier four-source work.

Use manifests, dictionaries, collection receipts and validated census results first. Describe a shared schema once and reference it from its partitions. Inspect payloads to answer a specific missing census question. Account for every acquired product without requiring fresh structural validation of every record. Preserve recorded, measured, inferred, estimated and unknown evidence classes. File dates and filename hints are not verified observation periods.

The census does not construct the master, select scientific filters or imputations, or delete source data. Existing rulings remain binding. Unsupported readers and missing obtainable metadata remain actionable technical work. Real source limitations retain their evidence and effect.

## Install and resume

Upload **substancenet_census_update_v12.py** to the Droplet home directory, then run:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --stop &&
python3 ~/substancenet_census_update_v12.py \
  --runtime ~/substancenet-runtime --repo ~/SubstanceNet --wait-for-idle &&
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 0 --budget-usd 20 --project-budget-usd 650
```

The example preserves the latest run's $20 launch allowance and $650 cumulative project ceiling. Both remain command-line parameters. Explicit local or GitHub controls can override command-line defaults; status shows effective values. Existing private credentials are reused.

The installer waits for the shared supervisor lock, verifies its embedded package and backs up replaced runtime files. It preserves original data, credentials, owner controls, source receipts and spending history. Completed compatible metadata and representation measurements are reused after input and completion checks. New independent catalog tasks also retain reusable completion receipts. Older checked reader bundles remain preserved as evidence. The update includes the previously inspected ACS corrections; checked activations must match the installed code binding.

## Continuous supervision

The supervisor receives technical failures and throughput observations during preparation, source processing, measurements, catalog export and publication. Independent jobs keep running during diagnosis. A checked correction applies to the affected unfinished work; a completed job is reused when its input and output receipts still validate.

Measurements and catalog exports are separate jobs under the same parent concurrency and memory authority. They do not open a nested worker pool or reserve all available RAM for a single analysis process. The agent can change worker implementations, add helpers, revise grouping and edit the scheduling policy. Parent checks retain the owner spending limits, resource accounting and evidence contracts.

The normal sequence is inventory and metadata, followed by independently ready catalog and representation jobs. A final assembly step validates their receipts and produces one consistent report and manifest. Dependent work waits for its actual prerequisite. It does not hold unrelated measurements or exports.

## Results and progress

`STATUS.md`, `PROGRESS.md` and the terminal show a six-stage workflow, current agent action, individual worker operations, job counts, measurement outcomes, unresolved issues, questions, idle-capacity reasons, spending, effective controls and publication state. Stages may run concurrently. Stage counts are not presented as an elapsed-time percentage. Completed metadata is separate from final analysis.

The report is `census/first-2025-12/REPORT.md`. During work it is explicitly provisional. `SOURCE_SUMMARY.csv` and `OVERVIEW.json` expose comparable source sizes, types, grain and temporal coverage as evidence becomes available. Detailed catalogs and the final report supplement this overview; a slow source does not conceal established census facts.

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --status
```

Independent work continues during technical repairs. Repair success is established by affected production work, not solely by a focused test. Technical failures belong in progress and issue records. Questions are for missing owner decisions, credential availability or authorized funds. Settled questions are acknowledged and resolved when their conditions clear.

## Direct the running agent

Edit the settings table or `## Instructions` in `OVERRIDES.md`, answer the actual question in `QUESTIONS.md`, or use another shell:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py status

~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py instruct \
  'Resolve missing temporal coverage from the retained source documentation.'

~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py set budget_usd 20
```

`set action pause`, `set action run` and `set action stop` provide persistent local control. Pause prevents new work while current operations checkpoint or finish. The entry point's `--stop` is a one-time orderly stop consumed by the next normal launch. `clear budget_usd` removes that local override; `clear --all` clears local settings, instructions and answers while retaining credentials.

Private credential entry remains available through `substancenet_census_control.py credentials OPENAI_API_KEY`, or a supported Git-token variable name. Secret values do not belong in GitHub files, command arguments or reports.

## Limits and operating parameters

| Setting | Default and purpose |
|---|---|
| Overall run time | `--minutes 0`: no total time cutoff. |
| Total profile reads | `--profile-read-gib 0`: no aggregate byte cutoff. |
| Retained metadata size | `--metadata-max-mib 0`: no document-size cutoff. |
| Model calls / repair packets / repair duration | No default total count or assignment-duration cutoff. Explicit zero call/packet allowance disables new model work. |
| Spending | Default $10 per launch and $650 project; the example explicitly requests $20. Existing charges and unresolved request reservations remain counted. |
| Workers | Auto, maximum 8 by default; no CPU-core cap. Available work and measured memory determine admission. |
| Targeted type/value inspection | 1,000 rows and 2 MiB by default when recorded metadata is insufficient. These are disclosed sample parameters, not proof of complete record-level validation. Required headers are not silently truncated. |
| Representation probes | Automatic for material unresolved estimates. Reuse matching measurements and group by encoding-relevant source/layout/type structure. Primary: 2 MiB / 1,000 rows / 120 seconds. One refinement: 8 MiB / 4,000 rows / 480 seconds, only on measured instability or incomplete records. These bound an estimate, not the source inventory. Native/reference totals remain available independently. |
| Aggregate probe allowance | Initially derived per planned layout group: up to 10 MiB, 600 seconds and two attempts, with a 64 MiB temporary-space estimate above the disk reserve. Automatic allowances extend visibly for finite repaired or interrupted work. Explicit positive owner limits retain previous charges and remain enforced. Sequentially compressed TAR members need an existing extracted copy, seek index or prior measurement; the estimator does not decompress an entire archive to reach a sample. |
| Probe overrides | Zero `--probe-read-mib`, `--probe-minutes` and `--max-probes` derive allowances from the actual finite plan. Positive owner limits leave unfinished measurements labeled unfinished. |
| Memory | Adaptive isolated-worker admission; 768 MiB operating reserve and 512 MiB repair reserve. Source admission starts at least at 512 MiB and considers actual runnable concurrency. Generic catalog, measurement and preparation jobs normally start with a 512 MiB estimate or their measured need; the checked policy can suggest a different grant. Growth review occurs at 75% of the assigned working set or address-space allowance. Free capacity can be granted before the 92% pressure threshold; host headroom and competing reservations remain protected. Repair shell commands also start at a learned 512 MiB reservation and grow under the same host/peer accounting. Worker exit releases its memory. |
| Memory recovery | Generic jobs retry with a larger learned grant while a larger safe grant is possible, then request a smaller working-set method from the agent. Source workers retain the previous two automatic retries before diagnosis. A failed reservation requests the greater of 1.7 times its prior allowance or 1.5 times its observed peak; successful observations retain at least 1.3 times the peak. This is a recovery policy, not a lifetime attempt limit. |
| Child processes | 15 seconds of checkpoint grace after a stop/restart request. Numerical libraries use one thread per worker to avoid multiplying the worker pool. |
| Disk reserve | 5 decimal GB by default; capacity holds are visible and rechecked. |
| Stalled-work review | 300 seconds without measurable progress requests diagnosis by default. Sustained inefficient progress is also reviewable. Diagnosis is not automatic cancellation or a total runtime limit. |
| Model request and repair shell | Existing 120-second per-operation defaults. Recoverable timeouts retain continuation; they are not total repair limits. |
| Model/tool buffers | Existing 120,000-byte model input, 5,000 output tokens, 500,000-byte individual code file, and paged tool reads. Larger implementations can use helper modules. These are work buffers, not census data limits. |
| Tool and catalog buffers | Repair commands: 20,000 characters; shell-output tail: 12,000 bytes; focused-check tail: 6,000 bytes; paged reads: 24,000 bytes. Catalog shards: 16 MiB, with lossless fragments for oversized records. These bounds do not drop catalog evidence. |
| API recovery | Transient-service retry delay starts at 15 seconds and doubles to 300 seconds; a longer provider Retry-After is honored. No lifetime retry-count ceiling. |
| Model | Existing gpt-6.2-sol with low reasoning effort. Effort remains a live setting; model selection is not a live control in this release. |
| Live controls and reporting | Local controls every second; GitHub controls every 15 seconds; terminal and provisional overview normally every 30 seconds; normal GitHub publication every 300 seconds plus events. |

`LIVE_CONTROLS.md` is the complete setting reference. Samples, estimates, fallback representations and deferred decisions remain explicit. A sample does not become an exact full-data measurement when a loop ends.

Runtime catalog cleanup preserves active and referenced catalogs, including reused older catalogs. Source cleanup remains a proposal. Final completion requires source accounting and analyses with explicit limitations, plus confirmed publication when enabled.

Immutable nested catalog evidence is referenced through checked durable dependencies. Linked catalogs use SQLite format version 2; current readers accept versions 1 and 2. A missing dependency fails explicitly. Runtime cleanup preserves the full dependency chain. Public artifact catalogs retain all acquired objects and confirmed locations; large unconfirmed candidate-location lists remain accessible through exact retained catalog references.

