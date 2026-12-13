# Control the running census

The running census reads owner instructions, runtime settings, and question answers. Numeric settings have requested/applied revisions. Free-form direction has a separate review state: requested, under review, reviewed, checked change ready, or in effect. Reading an instruction is not reported as implementing it. Ordinary polling and numeric acknowledgements do not use model calls.

## Edit GitHub

Use `OVERRIDES.md` for settings and current instructions. Keep the existing acknowledged credential incident row. Add or edit rows in its existing **Supervisor Settings** table. For example:

```markdown
| Setting | Value |
|---|---|
| action | run |
| max_model_calls | none |
| max_repair_packets | none |
| repair_minutes | none |
| budget_usd | 10 |
| project_budget_usd | 650 |
| workers | auto |
| max_workers | 8 |
```

Put task direction under `## Instructions`. Changed prose queues an agent review even when no technical failure exists. It reaches an active model request at its next request boundary. The agent can change worker methods, add helpers, regroup measurement/catalog work, and revise the scheduling policy. Healthy independent work continues. An affected unfinished job can checkpoint and retry under a checked correction; valid completed work is reused.

For example, an instruction can prioritize unresolved measurement groups while catalog exports continue. Ordinary changes to `max_workers`, pause/resume, spending or sampling controls apply directly. A request that needs new code is recorded as reviewed or ready before the revised method is actually selected. A no-change review records its explanation without claiming that a patch was applied.

Use `QUESTIONS.md` to answer the agent. Current questions have stable identifiers beginning with Q-045 and an **Answer:** field. Write the answer there and commit the edit. Prior ruled questions remain preserved. Do not place credentials in either file.

An explicit runtime assignment in an owner answer changes that setting directly. For example, `budget_usd=20`, `project_budget_usd=700`, or `max_model_calls=none` on its own line uses the same validation as the settings table. Multiple assignments can use separate lines or semicolons. Question wording and suggested choices do not authorize a change; the owner must put the assignment in **Answer:**. Ordinary prose answers become agent instructions. A newer explicit change to a setting supersedes the older direction for that setting. Historical answers remain preserved and do not reapply themselves whenever the agent publishes status. Contradictory newly changed answers received together are reported; the prior value remains active until that ambiguity is clarified.

A malformed setting leaves the last valid settings active. Status identifies the field that needs correction. A new GitHub status commit by the agent does not itself count as a new owner instruction.

## Direct shell control

The local interface is available from another shell while the census runs:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py --help
```

Pause admission and repair work:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py set action pause
```

Resume:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py set action run
```

Change a spending allowance explicitly:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py set budget_usd 20
```

Give a new instruction or answer a question:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py instruct \
  'Prioritize the current native-reader failures; keep independent profiling moving.'

~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py answer Q-045 \
  'Use the original measure and document its limitations.'
```

The examples for spending and question answers illustrate explicit owner choices; they are not automatically applied by installation.

Explicit local `set` fields remain pinned until cleared. Otherwise, the latest observed explicit change to each setting wins: a new answer can change a setting, a later edit to that setting in `OVERRIDES.md` supersedes the answer, and a later question answer can supersede that table value. Older answers remain as history. A direct local answer received with a remote fetch takes precedence for that observation; later explicit owner changes can supersede it. A local answer replaces the remote answer for the same question. Return one pinned local setting to current owner/default control:

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py clear budget_usd
```

`clear --all` clears local settings, instructions, and answers. Private credentials are retained. `status` shows requested local settings and the last acknowledged application. `set action stop` requests exit and remains a local instruction until changed to `run`; use `pause` when the agent should remain available for live direction.

## Replace a credential privately

Use the hidden prompt. The running census loads the replacement at its next control poll; no credential value enters a question, report, command argument, or repository file.

```bash
~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py credentials OPENAI_API_KEY

~/substancenet-runtime/.venv/bin/python \
  ~/substancenet-runtime/substancenet_census_control.py credentials SUBSTANCENET_RELEASE_TOKEN
```

The OpenAI key and GitHub token are distinct credentials. Private saved values override inherited shell values for the census. Blank input explicitly removes that private variable from the running process. Correcting a credential permits authentication-held work to be reconsidered without deleting the spending ledger or source checkpoints.

The private command supports `OPENAI_API_KEY`, `SUBSTANCENET_RELEASE_TOKEN`, `GITHUB_TOKEN`, `GH_TOKEN`, and `GITHUB_API_TOKEN`. Source-specific credentials continue to use the existing environment; this census does not restart closed acquisition work.

## Exposed controls

Defaults come from the current launch arguments. GitHub settings override those defaults; explicit local settings override GitHub.

| Setting | Meaning |
|---|---|
| `action` | `run`, `pause`, or `stop`; `resume` also means `run`. |
| `workers` | `auto` or an explicit positive worker count. |
| `max_workers` | Positive concurrency ceiling across independently ready jobs, subject to measured memory and temporary-space admission. No CPU-core cap is added. |
| `budget_usd` | Dollar allowance for this launch. Zero disables new model spending. |
| `project_budget_usd` | Cumulative project dollar ceiling, including retained reservations. |
| `max_model_calls` | `none` for no total call cutoff; a positive integer sets one; zero disables model calls. |
| `max_repair_packets` | `none` for no packet cutoff; a positive integer sets one; zero disables new repair packets. |
| `repair_minutes` | `none` for no repair-lifetime deadline; a positive number sets an explicit deadline. |
| `reasoning_effort` | `low`, `medium`, or `high`. |
| `repair_request_seconds` | Positive timeout for one API request; default 120 seconds. |
| `repair_shell_seconds` | Positive timeout for one repair shell operation or focused check; default 120 seconds. |
| `repair_max_input_bytes` | Positive input-context working bound; default 120,000 bytes. |
| `repair_max_output_tokens` | Positive maximum output for one API response; default 5,000 tokens. |
| `worker_stall_seconds` | No-progress or sustained-cost interval before requesting diagnosis across preparation, source, measurement, catalog and publication work; zero disables that trigger. It is not a work timeout. |
| `controls_seconds` | Positive owner-control polling interval; default 15 seconds. |
| `reserve_gb` | Free-disk reserve for admission. |
| `profile_read_gib` | Total optional read allowance; zero means no total cutoff. |
| `metadata_max_mib` | Optional per-document metadata allowance; zero means no cutoff. |
| `sample_rows`, `sample_bytes` | Targeted inspections when retained metadata is insufficient. Recorded declarations remain distinct from inferred fields/types; a sample does not certify every record or every possible JSON key. |
| `probe_read_mib`, `probe_minutes`, `max_probes` | Representation-measurement controls; zero uses the workload-derived plan with visible extensions for finite repair/resume work. Positive limits remain enforced and preserve prior charges when changed live. |
| `shell_seconds`, `github_seconds` | Terminal heartbeat and normal GitHub report intervals. |

Per-operation time and context bounds control an individual request or command. They are distinct from total work cutoffs. When such a bound is the actual obstruction, the status/question must identify it so the owner or delegated agent can change the approach rather than silently abandoning the source.
