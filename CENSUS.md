# Run and direct the SubstanceNet census

Current runtime: **2026-12-census-9**.

The agent completes the census of the closed `first-2025-12` collection. It inventories retained data, describes native structures and coverage, assesses relationships and source contributions, measures representation costs, and prepares construction and cleanup proposals. Valid source and artifact checkpoints remain reusable.

## Install this release

Use the supplied **substancenet_census_update_v9.py** installer. Older installers in archived repository paths do not install this version. The new installer checks the installed version, uses the existing shared supervisor lock, and backs up replaced files. It preserves data, credentials, owner controls, receipts, and spending history.

After uploading the file to your home directory on the Droplet:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --stop &&
python3 ~/substancenet_census_update_v9.py \
  --runtime ~/substancenet-runtime --repo ~/SubstanceNet --wait-for-idle &&
~/substancenet-runtime/.venv/bin/python -u \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --production-root /mnt/substancenet_data --minutes 0
```

No new model key or Git token is required when existing credentials work. The agent reuses exported credentials and its private credential store. The model key belongs in `OPENAI_API_KEY`; repository credentials belong in `SUBSTANCENET_RELEASE_TOKEN` or another supported Git token variable.

## Live control from GitHub

Edit the existing settings table in `OVERRIDES.md`. Keep its acknowledged credential incident row. These defaults are explicit:

```markdown
| Setting | Value |
|---|---|
| Acknowledged credential incidents | da57bab |
| action | run |
| workers | auto |
| max_workers | 8 |
| budget_usd | 10 |
| project_budget_usd | 650 |
| max_model_calls | none |
| max_repair_packets | none |
| repair_minutes | none |
```

`none` means no count or assignment-duration cutoff. Existing monetary ceilings remain enforced, including pending request reservations. A zero model-call or packet allowance disables new model work. It does not mean unlimited.

Put current task direction under `## Instructions`. The repair agent receives changed prose at its next model-request boundary. Numeric settings change the running supervisor directly. Status records requested and applied revisions and the effective settings. Invalid edits retain the last valid settings and produce an explicit control error.

Answer current questions in the `**Answer:**` field in `QUESTIONS.md`. For an explicit setting change, an answer can contain a standalone assignment such as `budget_usd=20`. That is an owner decision, not a default increase. Prior questions and rulings remain visible; later explicit owner directions supersede earlier settings.

Remote controls are fetched every 15 seconds by default. Local controls are checked every second. Agent-generated status commits do not count as new owner instructions and do not trigger model review by themselves.

## Live control from another shell

These commands target `~/SubstanceNet` by default. They work while the census is running.

```bash
# Read effective settings, applied revision, and open questions.
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py status

# Pause new work; current source operations finish and retain their checkpoints.
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py set action pause

# Resume without restarting.
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py set action run

# Change concurrency. Actual admission still depends on memory and disk.
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py set max_workers 12

# Supply task direction.
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py instruct \
  'Prioritize the current reader failures while independent profiling continues.'

# Answer the actual question number shown in status.
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py answer Q-045 \
  'Use the original measure and document its limitations.'
```

Explicit local settings override GitHub until cleared. Use `clear budget_usd`, for example, to return that field to remote control. `clear --all` clears local settings, instructions, and answers; it retains private credentials.

Use the private credential prompt when a credential must be supplied or replaced:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py credentials OPENAI_API_KEY
```

Input is hidden and saved outside the repository with private permissions. The running process reloads it and recreates its model client. The same command supports `SUBSTANCENET_RELEASE_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN`, and `GITHUB_API_TOKEN`. Credential values never belong in questions, overrides, command arguments, or reports.

## Status, waiting, and stopping

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_execution_census.py \
  --repo ~/SubstanceNet --status
```

The agent keeps independent work moving during repairs. Temporary service or capacity failures are retried when their condition changes. Missing credentials, insufficient authorized funds, conflicting owner edits, or genuine missing evidence are named explicitly. A waiting agent stays available for live direction and makes no model calls merely to wait.

`--minutes 0` has no overall time cutoff. `--exit-when-blocked` is an explicit batch-mode option for an incomplete report and exit; it is not the default. Disabling model repairs does not disable the live control interface.

`--no-publish` disables remote synchronization and publication. It does not disable model repairs; checked corrections can run from immutable private bundles. `--no-development` separately disables model repairs.

`set action stop` requests exit and remains an explicit local instruction until changed to `run`. The existing `--stop` command is an orderly one-time stop request; a later normal launch consumes that saved stop and resumes.

## Resource and measurement controls

| Control | Default and meaning |
|---|---|
| Concurrent source workers | 8 requested; no CPU-core or arbitrary 16-worker cap. Available work and measured memory determine actual admission. |
| Operating RAM reserve | 768 MiB; protects the supervisor and operating system. |
| Repair RAM reserve | 512 MiB; keeps capacity available for technical diagnosis and checks. |
| Initial source working set | At least 512 MiB when capacity permits; grows from observed demand. Source processes release memory on exit. |
| Memory retries | Two larger-memory attempts, then diagnosis of a smaller-memory implementation; this does not end the census. |
| Disk reserve | `reserve_gb=5`; capacity is rechecked rather than causing an automatic exit. |
| No-progress diagnosis | `worker_stall_seconds=300`; requests diagnosis, not automatic failure of a progressing long task. |
| Total profile read cutoff | `profile_read_gib=0`: none. |
| Metadata document cutoff | `metadata_max_mib=0`: none. |
| Value-statistics samples | `sample_rows=1000`, `sample_bytes=2097152`; native tables and required fields remain exhaustively described. |
| Representation measurements | Zero probe overrides mean an allowance derived from all planned source/schema/format/grain groups. Unmeasured groups remain unfinished. |
| One representation group | Primary sample: 16 MiB, 10,000 rows, 120 seconds. At most one refinement: 64 MiB, 40,000 rows, 480 seconds. Refinement follows multiple tables, over 25% chunk-density difference, or failure to fit one complete record. These sample sizes are implementation parameters the repair agent can revise. |
| Probe operation and workspace | Aggregate automatic allowance: 80 MiB, 600 seconds, two attempts per group; temporary-space estimate 512 MiB above the disk reserve; interpreter check 30 seconds. `probe_minutes` changes the aggregate allowance, not the 120/480-second per-attempt deadlines. A per-attempt timeout remains an explicit repairable issue. |
| Model request operation | `repair_request_seconds=120`; a timeout is a recoverable request condition, not a lifetime call cutoff. Unknown charges stay reserved. |
| Repair shell operation | `repair_shell_seconds=120`; adjustable live. Private work and pending tool steps survive interruptions. |
| Model input/output buffers | `repair_max_input_bytes=120000`, `repair_max_output_tokens=5000`; ranged reads, precise edits, and retained continuation avoid whole-module rewrites. |
| Individual repair file | 500,000 bytes in the shared worker's file tool; split larger implementations into supported helper modules. This is a code-file tool bound, not a source-data or total-work limit. |
| Repair tool text buffers | Shell command 20,000 characters; returned shell output 12,000-byte tail; focused-check output 6,000-byte tail; paged file reads target 24,000 bytes. Read longer evidence in ranges or write command output to a file. These are fixed tool buffers in this release. |
| Model | Existing `gpt-6.2-sol`, reasoning effort `low`; effort can be changed through live controls. |
| Child checkpoint grace | 15 seconds after an explicit stop or cooperative restart before the owned child is terminated. Durable work remains retained. |
| Legacy `--batches` | Deprecated; accepted only for compatibility and reported as having no scheduling effect. |

The complete setting reference is installed as `census_update/LIVE_CONTROLS.md` and published beside the census progress report as `LIVE_CONTROLS.md`. Work buffers and individual-operation timeouts do not certify unfinished work as complete. The RAM reserves and child checkpoint grace are implementation parameters, not live owner settings in this release. The agent can revise supported reader/analysis helpers and install private Python dependencies; replacing the running supervisor, publisher, or memory controller still requires a runtime update.

Conversion measurements cover supported local delimited, JSON, and workbook tables. Remote-only payloads and unsupported native formats retain their native representation with explicit reasons. Unsupported counts/sizes remain `Unknown` and use native fallback; the report does not assert an all-Parquet estimate for them. Markdown summaries show selected examples; the full catalogs retain membership and evidence. Serialization uses 16 MiB shards and lossless 1 MiB fragments for oversized records.

## Publication and completion

`STATUS.md` links detailed work and issues under `census/first-2025-12/`. Terminal and GitHub counts come from the same state. The report distinguishes completed local work from confirmed remote publication.

Publication outages do not prevent safe local census work. The agent preserves local commits, synchronizes later owner edits, and retries publishing. Concurrent question answers and generated question updates are merged while retaining settled rulings and unrelated owner text. Final completion requires all six stages, all required evidence, and confirmed publication when publication is enabled.

Verified earlier reader corrections remain available for their exact targets after an upgrade. Changed or newly supplied local files are detected using source inventory observations, without repeated payload hashing. Working fixtures, backups, license notices, and real acquired datasets retain distinct dispositions.

The census does not reopen collection or silently choose new scientific filters, imputations, geographic mappings, or graph edges. Those remain explicit owner decisions. Runtime catalog cleanup runs only after complete work and confirmed publication, with no active workers or analysis. It deletes only recognized, unreferenced runtime databases, retains a private audit, and preserves originals, active references, recovery evidence, and artifact checkpoints. An unknown reference holds cleanup without turning completed science into a failed run.
