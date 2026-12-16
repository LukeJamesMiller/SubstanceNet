# Parquet master runtime reference

## Current authority and result

[AGENTS.md](AGENTS.md) is the concise operating contract. [OVERRIDES.md](OVERRIDES.md#current-owner-directions) records current owner directions. [The scientific handoff](protocols/parquet_master_handoff.md) retains the representation, lineage and release requirements. This reference describes the current implementation; it does not prescribe a new fixed sequence of model actions.

The master already has substantial conversion output. Read the [current overview](STATUS.md), [detailed report](MASTER_PROGRESS.md) and [recorded state](master/first-2025-12/progress.json) for its latest production checkpoint and spending. Updating code does not itself advance production work or reset accounting.

| Identity | Existing value |
|---|---|
| Snapshot | `first-2025-12` |
| Frozen input revision | `6dd302787fbf6995ac15d32c2b5fc8e37192d8e3` |
| Run | `20261215T192551Z-parquet-master-118f5e67` |
| Task key | `517bfebe48b5ebafe1c6` |
| Runtime/repository identity | `e9ec1268e482f85d` |
| Accounting epoch | `parquet-master-v1` |
| Limits | Set through owner commands or the current settings table; charges and reservations remain in the existing epoch |

Collection, census and storage cleanup are complete. The master, whole-inventory coverage and linked release package remain unfinished.

## Components

| Component | Responsibility |
|---|---|
| [substancenet_master.py](substancenet_master.py) | Supervisor, controls, accounting integration, durable state, tools and completion gate |
| [substancenet_master_catalog.py](substancenet_master_catalog.py) | Manifest-aware frozen catalog reconstruction and exact input restoration |
| [substancenet_master_data.py](substancenet_master_data.py) | Conversion, immutable receipts, native identity, provenance and read-only access |
| [substancenet_master_batch.py](substancenet_master_batch.py) / [parallel.py](substancenet_master_parallel.py) | Deterministic conversion batches, resource admission and original job journal |
| [dispatch.py](substancenet_master_dispatch.py) / [workflow.py](substancenet_master_workflow.py) | One census-wide pool across independent source families; background execution while the supervisor handles engineering |
| [coverage.py](substancenet_master_coverage.py) | Approximate file progress from indexed census and existing output metadata |
| [sources.py](substancenet_master_sources.py) | One sibling source-document map and native-row tracing over retained Parquet tables |
| [memory.py](substancenet_master_memory.py) / [history.py](substancenet_master_history.py) | Durable plans, retained tool results and searchable findings |
| [repairs.py](substancenet_master_repairs.py) | Delegated engineering tasks and their recorded outcomes |
| [reporting.py](substancenet_master_reporting.py) | Evidence-based terminal and Markdown reporting |
| [reconcile.py](substancenet_master_reconcile.py) | Associate retained outputs and canonical inventory dispositions |
| [outcomes.py](substancenet_master_outcomes.py) | Reuse previously accepted output for an original job, verify scoped repair outcomes and count original identities |
| Source-specific master helpers | Native readers, layouts, artifact bindings and recorded transformations |
| [resume helper](substancenet_master_resume_parallel.py) | Orderly update and same-run resume, preserving work and accounting |
| [substancenet](substancenet) / [owner CLI](substancenet_master_control.py) | Human commands for monitoring, budgets, workers, pause, resume, stop and owner input |
| [owner controls](substancenet_master_controls.py) | Current Markdown and stage-specific local requests, validated without changing accounting |

The master still depends on [substancenet_census_closeout.py](substancenet_census_closeout.py), [substancenet_storage_finish.py](substancenet_storage_finish.py), and the installed runtime outside the repository. Their historical names do not make them obsolete. [Environment details](RUNTIME_NOTES.md)

## Operations on the droplet

Use the existing authenticated `substancenet` account. These paths refer to the droplet; a ChatGPT scratch checkout is a separate machine.

### Install the command interface

The first update installs the new owner command without starting work:

```bash
curl -fsSL https://raw.githubusercontent.com/LukeJamesMiller/SubstanceNet/main/substancenet_master_resume_parallel.py -o /tmp/substancenet-master-update.py
~/substancenet-runtime/.venv/bin/python /tmp/substancenet-master-update.py --repo ~/SubstanceNet --update-only
```

### Owner commands

Use the full path `~/SubstanceNet/substancenet`, or define this shortcut once per shell session:

```bash
alias substancenet="$HOME/SubstanceNet/substancenet"
```

| Command | Behavior |
|---|---|
| `substancenet status` | Saved progress, live ledger totals, process-lock observation and requested/applied controls. No model request. |
| `substancenet status --watch 10` | Repeat the read-only status every ten seconds; Ctrl+C stops monitoring. |
| `substancenet status --json` | Structured status for scripts. |
| `substancenet budget --run 60 --project 200` | Example: set a $60 total run cap and $200 cumulative cap. Preserve charges and reservations; do not start work. |
| `substancenet pause` | Request a pause. The running supervisor applies it at a control poll; active work reaches its stopping boundary. |
| `substancenet resume` | Resume an active paused master, or launch the stopped master in the foreground with the same run identity. |
| `substancenet stop` | Request an orderly stop and retain completed output, journals and accounting. |
| `substancenet start --new-run` | Explicitly start another run allowance under the cumulative cap. Existing work and total project spending remain. |
| `substancenet workers 8` | Set the requested conversion-worker count within the current ceiling. Resource admission still applies. |
| `substancenet workers 12 --max 12` | Example: change the owner ceiling and target together. |
| `substancenet reporting --shell-seconds 30 --github-seconds 300` | Set shell and GitHub reporting intervals. |
| `substancenet controls` | Show requested controls, their sources and the last runtime application. |
| `substancenet controls --use-github` | Clear local master setting overrides and follow the current GitHub table. |
| `substancenet instruct "Prioritize the retained repair reports."` | Replace the current local owner instruction. |
| `substancenet answer Q-054 "Answer text"` | Answer that question through the existing owner-input channel. |
| `substancenet check` | Check the runtime, contracts, controls and credential availability without model requests. Run while the master is stopped. |
| `substancenet update` | Safely stop if necessary, install the latest code and leave stopped. |
| `substancenet update --resume` | Install, then explicitly resume the same run. |
| `substancenet --help` | Show all commands; each command also accepts `--help`. |

Budget values are total caps, not additional dollars. Raising the current run cap from $30 to $60 leaves $60 minus that run's existing charges and reservations available, subject to the cumulative cap. Saving a budget does not restart a stopped process. To continue the same run after changing its allowance, use `substancenet resume`. An unchanged budget-blocked run remains blocked.

Local command settings override the [Supervisor Settings table](OVERRIDES.md#supervisor-settings) until cleared with `controls --use-github`. The table remains an active GitHub interface: edit and commit its values. The current process normally reads local requests within 15 seconds and fetches GitHub controls about once per minute. `controls` distinguishes saved requests from actual runtime application. The compatibility JSON is not a required user interface. Instructions and question answers retain their existing Markdown interfaces.

`resume` and `start` run in the foreground when no master is active. `start --minutes 120` adds an elapsed two-hour cutoff; zero means no time cutoff. Use the established persistent terminal/tmux arrangement when needed. Ctrl+C on the foreground master requests an orderly stop. Ctrl+C on `status --watch` only stops monitoring.

The [update helper](substancenet_master_resume_parallel.py) waits for the supervisor lock, preserves local changes and updates with a fast-forward. Overlapping edits to runtime Python files and checks are retained by exact stash object ID with private base/local/patch copies. Clean three-way merges are reapplied. Conflicting repairs keep the published implementation active and enter the supervisor's repair queue with the saved evidence. Owner instructions, controls and source data are not treated as replaceable code repairs. Code changes take effect when a new Python process loads them. Existing generated-report stashes remain available for recovery. The legacy direct `substancenet_master.py --status`, `--stop`, `--check` and run flags remain supported.

No command in this table deletes production data or resets the spending epoch. A new run exists only when explicitly requested with `start --new-run`.

## State and retained evidence

Resolve current paths from the private `parquet-master/latest.json` and task receipt. The recorded work root is `/mnt/substancenet_data/parquet-master/517bfebe48b5ebafe1c6`.

| Evidence | Use |
|---|---|
| Private master accounting database | Charged spending and unsettled reservations |
| Conversation, plan and saved tool receipts | Established findings; retrieve rather than repeat inspections |
| Private `context-exchange-<sha256>.json` archives | Exact oversized completed exchanges; the compacted journal retains bounded readable references without replaying work |
| `repair-agents/tasks.json` and per-task results | Returned engineering work and outstanding application |
| `parallel_batches.sqlite3` | Original conversion jobs, attempts, failures and holds |
| `catalog.sqlite3` | Manifest-aware frozen inventory |
| `TABLE.json` and conversion receipts | Actual output identities, counts, locators and immutable conversion evidence |
| Reconciliation journal | Association of retained outputs with canonical tables and dispositions |
| `output-associations/` and the private original-outcomes checkpoint | Immutable adoption evidence and unique original-task advancement across reported intervals |
| Release manifests and coverage reports | Package/access readiness and remaining gaps |

Reuse returned repair results before commissioning the same investigation again. A returned report is not proof that a patch was executed or that the original table advanced. Returned reports remain an integration queue and occupy no active repair execution slot.

## Representation and provenance

The [scientific contract](protocols/parquet_master_handoff.md#6-parquet-representation-contract) defines the source-native representation. Its [row-to-source mapping requirements](protocols/parquet_master_handoff.md#7-provenance-companion-and-stable-identities) govern the companion.

Keep physical conversion, upstream-provenance completeness and release disposition distinct for the same canonical table. An explicit gap may coexist with usable private conversion. It cannot be hidden by declaring a pilot successful or acknowledging a diagnosis. Existing private outputs require a recorded identity-preserving association; they are not automatically public or additional unique coverage.

The completed census is the input authority. Its source-file, table and schema links are reused directly. An original/derived label or upstream recipe gap does not prevent lossless conversion of an identified retained input. The sibling source map preserves those labels and gaps while mapping the output record namespace and native row ordinal to its source document. It does not duplicate billions of row-level mappings or require a fresh source census.

Conversion fingerprints include descriptors and implementation identity. Metadata improvements must preserve immutable receipts and existing record IDs. Reuse compatible outputs; changing a module path or adding a provenance note is not by itself a reason to rehash or rebuild the corpus.

## Scheduling and restart

Current controls request eight conversion workers and allow three repair agents. Report observed activity separately from configuration. The coordinator admits independent work using measured memory, disk and I/O headroom. Workers can outnumber CPU cores. The installed baseline of approximately four effective cores and 8 GB RAM is not a fresh resource measurement.

Deterministic workers write independent outputs and durable receipts. Coordinated journal/manifest writes, accounting reservations, content locks and recovery remain runtime responsibilities. Engineering agents need capabilities appropriate to their assigned result. A blocked source does not stop unrelated useful work.

Version 8 starts the existing eligible census worklist in a background coordinator. `start_conversion([], [])` is the supervisor tool for broad dispatch; source/table filters are available for genuinely scoped retries. The pool draws from multiple source families and reuses validated prior outputs, including compatible pilot output through canonical adoption receipts. A small tail can legitimately use fewer workers. When four independent jobs fit resources, the target is at least four active workers, up to the current requested ceiling.

Repair discovery continues during conversion. The supervisor may inspect evidence, integrate shared fixes and publish commits while deterministic workers run. It uses `wait_for_work` when there is no engineering decision rather than repeatedly paying for status reasoning. Owner pause/stop reaches both the pool and repair agents; supervisor shutdown settles its child coordinator and outstanding billed requests. The conversion pool also checks its supervisor's process identity so a crashed parent cannot leave an uncontrolled intake loop.

The file worklist also supplies repair assignments for retained census files missing a reader or table mapping, even when those files never entered a batch journal. Ordinary unadmitted tables become repair candidates only after the broad dispatcher drains and the metadata coverage refreshes. Existing failed jobs, completed outputs and explicit non-data references are not duplicated in that queue.

### Models and repair escalation

The preferred supervisor is `gpt-6.2-astra` at medium effort; ordinary repair agents use `gpt-6.2-sol` at low effort. Every model must be priced by the installed accounting module before a request is reserved. If an older installed price table cannot price Astra, the supervisor explicitly reports a Sol fallback; the runtime does not invent rates or bypass the ledger. `set_supervisor_model` records a concrete escalation route and effort within existing caps.

`configure_repair` grants a settled task more evidence bytes, query time/rows, context, output, workspace or command capacity, or a different priced model/effort. `followup_repair` then continues a returned task using the retained result and the concrete capability change. Children may request these changes through structured escalation but cannot grant themselves resources or alter the monetary controls. SQLite source-cell size is separate from the bounded tool response. Large frozen text is read in bounded slices, without loading the entire object.

## Progress contract

[STATUS.md](STATUS.md) is the compact owner dashboard. [MASTER_PROGRESS.md](MASTER_PROGRESS.md) and [progress.json](master/first-2025-12/progress.json) provide supporting detail. [QUESTIONS.md](QUESTIONS.md#open-questions) and [OVERRIDES.md](OVERRIDES.md#current-owner-directions) remain owner input channels; generated reports must preserve their contents.

The dashboard computes an approximate census-file processing percentage automatically. Existing catalog table IDs are joined to canonical output receipts and grouped by source asset. Completed, partial, pending, blocked and non-data reference files are shown separately. The join uses metadata; it does not reopen source files, rehash Parquet or repeat census measurements. Cached joins refresh when their metadata changes. Master/source-map readiness and final packaging remain separate milestones. Duplicate family attempts and private pilots do not inflate the percentage.

## Completion evidence

The active private master deliverable is Parquet plus the row-to-source-document companion. `assemble_source_map` creates its entry point and companion from retained manifests. Existing conversion receipts establish the source association. The owner removed requirements for separate provenance validation or field traces. The corrected repository completion routine uses conversion receipts and the assembled row-to-source map, with output file presence/size used only to report actual missing or truncated deliverables. No representative reads or field-trace checks are invoked. An installed older revision still needs the corrected source before resumption; do not commission new paid verification work. Report the actual conversion coverage and mapping status from retained receipts, including genuine missing output or mapping. No release packaging is authorized in the current run. The historical separate `finish` tool verifies a subsequent upload-ready release under `<work_directory>/release/`; its requirements are outside the current task:

- `release_manifest.json` with state, release/snapshot/master-build identities, provenance schema version and frozen input revision.
- Explicit `snapshot`, `master`, `provenance` and `code` component manifests, with relative paths and hashes.
- Nonempty component file lists with release-relative paths, byte sizes and hashes; acyclic manifest references.
- `reports/coverage.parquet` and `reports/coverage.json` reconciling source/artifact/table/field dispositions.
- `reports/VALIDATION.md` and `reports/validation.json` recording checks actually performed and their evidence.
- Source notices, original package/member mappings, dependency/configuration identity and measured package inventory.

Coverage records distinguish converted tables, adopted Parquet, concrete exceptions and unfinished readers. Unaccounted objects and unresolved references cannot be hidden by batch totals. The accepted concrete exception policy comes from the scientific contract; missing readers remain engineering work.

Required validation categories are `inventory`, `parsing`, `values`, `counts`, `identity`, `references`, `direct_lineage`, `aggregate_lineage`, `time_geography`, `reuse`, `restart`, `package` and `access`. Each records a state and evidence references. This is a metadata/evidence gate, not a second payload scan. [Full completion requirements](protocols/parquet_master_handoff.md#13-validation-and-completion-criteria)

## Historical section links

<a id="launch-on-the-droplet"></a>
<a id="activate-the-parallel-conversion-update"></a>
<a id="initial-implementation"></a>
<a id="first-operations"></a>

Earlier launch, parallel-update and first-session recipes are preserved in the [exact pre-rework MASTER.md](docs/history/pre-autonomy-20261215/original-documents/MASTER.md). These anchors remain for existing links. Use the current operations above for present work.
