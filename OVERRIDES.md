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
| Run budget USD | 30 |
| Project budget USD | 200 |
| Workers | 8 |
| Max workers | 8 |
| Shell seconds | 30 |
| GitHub seconds | 300 |
| Max model calls | none |
| Acknowledged credential incidents | da57bab |

## Instructions

## Current owner directions

### Active intervention

**Stop production. Free substantial space on both the primary and data volumes. Report the results and stop.**

Astra, this is your only assignment until the owner explicitly lifts the hold. It supersedes earlier instructions to continue production. Safely settle work in flight. Keep queued work, including the row-56 retry, on hold. No conversions, source repairs, map rebuilds or master verification. Use Sol and local tools only for storage recovery.

Choose the largest safe releases under the [working storage rules](#working-storage). Aim for multi-GiB net gains on each volume. Moving files between volumes or making one batch fit is insufficient. Report before and after free space, actual bytes released and remaining blockers for each volume.

After recovery, or if further significant recovery is blocked, publish the findings and use the existing `substancenet stop` command for an orderly shutdown. Leave the master incomplete. Do not resume production, restart the controller or wait in a paid loop.

### Standing objective after owner release

**Finish the existing source-native Parquet master and indexed source map. Minimize the time and paid tokens needed for verified completion.** Reuse the completed collection and census. Include all usable structured data. Demonstrate actual reads and source lookup under the [scientific contract](protocols/parquet_master_handoff.md#13-validation-and-completion-criteria). File coverage alone cannot establish readiness.

### Operational ownership

Astra owns priorities, delegation, execution and recovery. Choose the work that most advances verified completion within effective owner controls, preservation obligations and [source rulings](QUESTIONS.md). Delegate independent engineering to Sol. Adjust tools, resources and effort as warranted. Use local programs for repetition and bookkeeping. Keep detailed evidence on disk. Retrieve what each decision needs and avoid repeated model calls on unchanged evidence.

#### Working storage

Astra may abandon unfinished work and discard reproducible working files. Weigh the cost of rebuilding later against the space recovered now.

While space blocks production, prioritize recovery in either repair mode. Defer new source work, optional controller changes and map rebuilds. Use existing receipts, check dependencies and settle affected readers and writers. When the exact original is preserved and accessible with its provenance, you may delete redundant input copies, temporary files from abandoned jobs and superseded map generations that can be rebuilt. A queued job can reacquire an input on demand. Keep files required by live dependencies, including accepted Parquet served directly from a cache. Respect locks and failed preflights. Leave disputed files in place and pursue other candidates.

Preserve originals, provenance, accepted output, useful repairs, local edits, immutable receipts, journals and the spending ledger. Retain task IDs, queued requests, blockers and outcomes. Reuse accepted results and prevent duplicate submissions. Redoing discarded computation is allowed. A storage interruption alone does not count as a failed repair.

Only after the owner lifts the production hold, resume parallel production when measured free space on each affected device covers peak demand for the next useful batch and safe checkpoints with reserves intact. Apply the same test to verification and map refreshes, including temporary files and any new generation alongside the current one. Keep bulk work on the production volume. Fetch inputs and GitHub context on demand and release disposable copies after last use. Keep eligible conversions moving within measured CPU, memory, disk, I/O and owner limits. Resolve shared constraints before retrying blocked work.

### Repairs

After the owner lifts the production hold, target census files missing from the master and unfinished portions of partial files. Prioritize source families where one fix is likely to complete the most files. Group by layout and failure evidence. Test a representative failure and a counterexample, then apply the fix across compatible tables. Preserve each original ID, validation result and exception. Reuse accepted output and unchanged evidence. Broaden checks only for a concrete risk.

Persist the 15/5 policy across restarts. Count each distinct returned fix awaiting integration or validation once. At 15 or more switch to **Implement fixes**. At 5 or fewer switch to **Solve blockers**. At 6–14 retain the saved mode, defaulting to Solve blockers if unset. Implement fixes suspends only new independent source investigations. Existing investigations, integration, validation, targeted follow-up, maintenance and eligible conversions continue. Remove a fix only after successful original-task validation or rejection with a recorded reason. Keep unresolved blockers queued.

Count a repair cycle once if it ran and evidence shows it failed on that specific problem. This includes delegated repairs and scoped retries. Exclude observations, missing prerequisites, shared holds, interruptions and inconclusive results. At five failures preserve history, document evidence in QUESTIONS.md and defer that problem until explicit owner resolution or continuation.

### Progress

Check directions at startup and periodically. Apply changes at safe boundaries. Record the revision received and evidence of application separately. Report family and file gains, actual workers and idle constraints. For each device distinguish verified reclaimable bytes, actual releases and measured free space before and after recovery. Wait locally for active work when no useful decision remains. If all progress requires owner action, record the blocker once and wait without paid polling.
