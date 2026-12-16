# User Overrides

[Current directions](#current-owner-directions) · [Agent contract](AGENTS.md) · [Owner commands](MASTER.md#owner-commands) · [Questions and rulings](QUESTIONS.md#open-questions)

## Master budget and continuity

Explicit local settings take precedence over the table until the owner clears them. Run and project limits include existing spending and reservations. Editing a limit neither authorizes a launch nor resets the `parquet-master-v1` ledger. [Effective settings at the last checkpoint](master/first-2025-12/progress.json)

<a id="superseded-and-completed-directions"></a>
<a id="current-task-build-the-parquet-master-interface-december-14-2026"></a>
<a id="execution-correction-repair-delegation-and-retained-findings-december-15-2026"></a>
<a id="remaining-master-scope"></a>
<a id="historical-task-finish-verified-backup-and-deletion-completed"></a>
<a id="historical-instruction-throughput-repair-implemented"></a>
<a id="historical-task-complete-the-census-finished"></a>
<a id="execution-and-repair"></a>
<a id="reporting"></a>
<a id="validation-and-scientific-scope"></a>
<a id="continuing-authorizations-and-storage"></a>
<a id="historical-instructions"></a>

[Previous directions and application records](https://github.com/LukeJamesMiller/SubstanceNet/blob/3f33044c0d1df248c0d0a256d50171f3166c8aef/OVERRIDES.md) · [Earlier history](docs/history/README.md)

## Supervisor Settings

| Setting | Value |
|---|---|
| Action | run |
| Run budget USD | 180 |
| Project budget USD | 250 |
| Workers | 8 |
| Max workers | 8 |
| Shell seconds | 30 |
| GitHub seconds | 300 |
| Max model calls | none |
| Acknowledged credential incidents | da57bab |

## Instructions

## Current owner directions

### Immediate owner instruction — report and stop (December 16, 2026)

For the existing run `20261215T192551Z-parquet-master-118f5e67`, cease all new conversion, repair, delegation and investigation immediately. This instruction supersedes prior directions to continue production. Use only retained logs, tool receipts, repair results, worklists and the ledger to publish one concise, evidence-based shutdown report in `MASTER_PROGRESS.md` (or a separate linked Markdown report) and summarize it in `STATUS.md`.

Explain what Astra and each Sol engineer actually did since 22:08 UTC, with tasks, timestamps, concrete results and evidence references; why conversion has been idle since 22:08 and Sol slots have remained unoccupied; why file/batch measurements are stale; why spending continued; the exact implementation and failure-count disposition of Q-058; what is integrated, validated, returned, blocked or unfinished; and what remains for safe resumption. Distinguish observed facts from unknowns. Report final measured coverage when inexpensive to obtain, verified master readiness separately, pending reservations, charges, and storage. Do not start new work merely to refresh measurements. Preserve all useful repairs, accepted Parquet, originals, provenance, journals, worklists, task identities and the spending ledger. Do not reset or change budgets.

Publish the report promptly using existing evidence, then immediately request an orderly stop using the existing `~/SubstanceNet/substancenet stop` owner command. Settle child processes and outstanding requests at safe boundaries. Do not launch, resume, restart, or continue paid work after this report. If publication fails, preserve the report locally and stop anyway. No additional investigation or paid polling is authorized.

**One-time owner budget decision for run `20261215T192551Z-parquet-master-118f5e67`.** I authorize total caps of $180 for this run and $250 for the project, including existing charges and reservations. Astra, check `substancenet controls` on this run. If the prior $130 run or $200 project limit is still pinned locally, apply this decision once through `~/SubstanceNet/substancenet budget` using `--run 180` and/or `--project 250` only for the corresponding unchanged local fields. Skip fields already effective from GitHub. Respect any newer owner change. Confirm the effective totals, record application and never replay this instruction. Preserve the ledger and all other controls. No new launch or restart is authorized by this decision.

**The owner has lifted the production hold.** The storage intervention ended with the [December 16 shutdown](https://github.com/LukeJamesMiller/SubstanceNet/blob/8aaa26496b9323bedda86ff86fbb8163257eed08/STATUS.md). Q-060 no longer blocks production. When the owner resumes the existing run, choose the next work from the retained queue and unfinished files using current resource measurements.

**Owner scope correction (December 16, 2026): The deliverable is the existing source-native Parquet master and a companion mapping output rows to the source document actually read.** Reuse the completed collection and census. Populate the source identifier and native row position from the conversion itself. Use existing receipts for already converted data. Source association requires no independent validation, field tracing, archive/member link investigation, documentary classification, upstream-lineage reconstruction, representative source lookup, or extra verification stage. Preserve existing metadata where available. Only fix a mapping if the actual row-to-source association is missing. Do not gate accepted conversion output or final assembly on these additional checks. If an old completion gate demands them, use the existing output and map plus conversion coverage to report completion or limitations; do not investigate merely to satisfy the old gate. This supersedes contradictory historical requirements in all repository documents and runtime procedures. No release packaging is part of this run. The shutdown remains in effect until explicit owner resumption.

### Operational ownership

Astra owns priorities, delegation, execution and recovery. Choose the work that most advances verified completion within effective owner controls, preservation obligations and [source rulings](QUESTIONS.md). Adjust tools, resources and effort as warranted. Use local programs for repetition and bookkeeping. Keep detailed evidence on disk. Retrieve what each decision needs and avoid repeated model calls on unchanged evidence.

**Keep Sol engineers occupied with useful, independent work.** Use up to all three slots for implementation, testing and validation while Astra coordinates shared changes. Reassess available work when a result returns or capacity opens. In either repair mode, delegate independent follow-up on existing fixes without waiting for the backlog to hit 15. Serialize only work with a concrete dependency or conflict. Reuse sound evidence and test the uncertainty that could change the decision. Avoid duplicate investigations and busywork.

#### Working storage

Astra may abandon unfinished work and discard reproducible working files. Release disposable intermediates during production when they cost more to keep than to rebuild. Use retained evidence to establish recoverability and recheck only what changed or remains uncertain.

Keep independent work moving when one job cannot fit. If storage blocks all useful production, prioritize recovery in either repair mode and continue as soon as useful work fits. Use existing receipts, check dependencies and settle affected readers and writers. When the exact original is preserved and accessible with its provenance, you may delete redundant input copies, temporary files from abandoned jobs and superseded map generations that can be rebuilt. A queued job can reacquire an input on demand. Keep files required by live dependencies, including accepted Parquet served directly from a cache. Respect locks and failed preflights. Leave disputed files in place and pursue other candidates.

Preserve originals, provenance, accepted output, useful repairs, local edits, immutable receipts, journals and the spending ledger. Retain task IDs, queued requests, blockers and outcomes. Reuse accepted results and prevent duplicate submissions. Redoing discarded computation is allowed. A storage interruption alone does not count as a failed repair.

Run eligible work in parallel when measured free space on each affected device covers peak demand for the next useful batch and safe checkpoints with reserves intact. Apply the same test to verification and map refreshes, including temporary files and any new generation alongside the current one. Keep bulk work on the production volume. Fetch inputs and GitHub context on demand and release disposable copies after last use. Keep eligible conversions moving within measured CPU, memory, disk, I/O and owner limits. Resolve shared constraints before retrying blocked work.

### Repairs

Target census files missing from the master and unfinished portions of partial files. Prioritize source families where one fix is likely to complete the most files. Group by layout and failure evidence. Test a representative failure and a counterexample, then apply the fix across compatible tables. Preserve each original ID, validation result and exception. Reuse accepted output and unchanged evidence. Broaden checks only for a concrete risk.

Persist the 15/5 policy across restarts. Count each distinct returned fix awaiting integration or validation once. At 15 or more switch to **Implement fixes**. At 5 or fewer switch to **Solve blockers**. At 6–14 retain the saved mode, defaulting to Solve blockers if unset. Implement fixes suspends only new independent source investigations. Existing investigations, integration, validation, targeted follow-up, maintenance and eligible conversions continue. Remove a fix only after successful original-task validation or rejection with a recorded reason. Keep unresolved blockers queued.

Count a repair cycle once if it ran and evidence shows it failed on that specific problem. This includes delegated repairs and scoped retries. Exclude observations, missing prerequisites, shared holds, interruptions and inconclusive results. At five failures preserve history, document evidence in QUESTIONS.md and defer that problem until explicit owner resolution or continuation.

### Progress

Check directions at startup and periodically. Apply changes at safe boundaries. Record the revision received and evidence of application separately. Keep the public activity description current. On each material change, use `record_decision` and write a short `next_action` in plain language for the shell and GitHub. Say what is happening, what is holding up work and what happens next. When engineering or conversion capacity is idle despite unfinished work, explain separately why additional agents or workers would not help and what would let them start. Distinguish returned reports, pending fixes and ready conversions. Report uncertainty honestly. Use the existing reporting cycle without extra model calls. Report family and file gains and actual workers. For each device distinguish verified reclaimable bytes, actual releases and measured free space before and after recovery. Wait locally for active work when no useful decision remains. If all progress requires owner action, record the blocker once and wait without paid polling.
