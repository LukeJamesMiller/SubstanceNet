# Run and direct the SubstanceNet census

Current runtime: **2026-12-census-11**.

## Required result

Produce a complete accounting of the closed `first-2025-12` collection: acquired products and artifacts; native tables, fields, data types, identifiers, units and grain; temporal coverage, frequency, pooled periods and vintages; conditional relationships; source contributions; storage and master-representation estimates; and future-snapshot and preservation proposals. Compare the full collection and the recorded four-source baseline where the baseline is explicitly identified. Missing baseline identities remain a named decision, never an invented source set.

Use manifests, dictionaries, collection receipts and validated census results first. Describe a shared schema once and reference it from its partitions. Inspect payloads to answer a specific missing census question. Account for every acquired product without requiring fresh structural validation of every record. Preserve recorded, measured, inferred, estimated and unknown evidence classes. File dates and filename hints are not verified observation periods.

The census does not construct the master, select scientific filters or imputations, or delete source data. Existing rulings remain binding. Unsupported readers and missing obtainable metadata remain actionable technical work. Real source limitations retain their evidence and effect.

## Install and resume

Upload **substancenet_census_update_v11.py** to the Droplet home directory, then run:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --stop &&
python3 ~/substancenet_census_update_v11.py \
  --runtime ~/substancenet-runtime --repo ~/SubstanceNet --wait-for-idle &&
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet \
  --production-root /mnt/substancenet_data \
  --minutes 0 --budget-usd 20 --project-budget-usd 650
```

The example preserves the latest run's $20 launch allowance and $650 cumulative project ceiling. Both remain command-line parameters. Explicit local or GitHub controls can override command-line defaults; status shows effective values. Existing private credentials are reused.

The installer waits for the shared supervisor lock, verifies its embedded package and backs up replaced runtime files. It preserves original data, credentials, owner controls, source receipts and spending history. Completed compatible catalogs are reused after input and completion checks. Older checked reader bundles remain preserved as evidence. The update incorporates the five inspected ACS corrections through 2026-12-13 14:56 UTC; later activations must match the installed code binding.

## Results and progress

`STATUS.md` and the terminal distinguish metadata still required from completed profiles awaiting final analysis. Both show the same execution facts: current work and workers, completed/total sources and artifacts, issues and next actions, spending, effective controls and publication state.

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
| Source workers | Auto, maximum 8 by default; no CPU-core cap. Available work and measured memory determine admission. |
| Targeted type/value inspection | 1,000 rows and 2 MiB by default when recorded metadata is insufficient. These are disclosed sample parameters, not proof of complete record-level validation. Required headers are not silently truncated. |
| Representation probes | Automatic for material unresolved estimates. Reuse matching measurements and group by encoding-relevant source/layout/type structure. Primary: 2 MiB / 1,000 rows / 120 seconds. One refinement: 8 MiB / 4,000 rows / 480 seconds, only on measured instability or incomplete records. These bound an estimate, not the source inventory. Native/reference totals remain available independently. |
| Aggregate probe allowance | Derived per planned layout group: up to 10 MiB, 600 seconds and two attempts, with a 64 MiB temporary-space estimate above the disk reserve. Explicit limits and failed measurements remain visible. Sequentially compressed TAR members need an existing extracted copy, seek index or prior measurement; the estimator does not decompress an entire archive to reach a sample. |
| Probe overrides | Zero `--probe-read-mib`, `--probe-minutes` and `--max-probes` derive allowances from the actual finite plan. Positive owner limits leave unfinished measurements labeled unfinished. |
| Memory | Adaptive isolated-worker admission; 768 MiB operating reserve and 512 MiB repair reserve. Initial source reservation at least 512 MiB, divided by actual runnable concurrency rather than configured idle slots; repair/analysis admission at least 128 MiB. Growth review at 75% of the assigned working set or address-space allowance. Free capacity can be granted before the 92% pressure threshold; host headroom and competing reservations remain protected. Worker exit releases its memory. |
| Memory recovery | Two automatic larger-memory retries, then agent diagnosis. Learned source memory requirements survive reader changes. A failed reservation requests the greater of 1.7 times its prior allowance or 1.5 times its observed peak; successful observations retain learned requirements and at least 1.3 times the peak. This does not end census work. |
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
