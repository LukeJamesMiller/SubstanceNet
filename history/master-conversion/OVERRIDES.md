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
| Action | stop |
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

### Completed owner instruction — shutdown on December 16, 2026

The owner instructed Astra to report its activity and stop. The [shutdown report](MASTER_SHUTDOWN.md) was published, and [the stopped checkpoint](https://github.com/LukeJamesMiller/SubstanceNet/blob/55129affa145cdc91203a585c44829791248553c/STATUS.md) confirms all workers stopped at 22:45:34 UTC. Retain the same run, work and accounting. The run remains stopped until explicit owner resumption. This completed reporting instruction is historical after a future explicit resume; do not replay it.

The existing caps of $180 for the run and $250 for the project were applied. Preserve actual charges and reservations. The previous production-hold and Q-060 directions are historical; the current owner stop governs.

**Owner scope correction (December 16, 2026): The deliverable is the existing source-native Parquet master and a companion mapping output rows to the source document actually read.** Reuse the completed collection and census. Populate the source identifier and native row position from the conversion itself. Use existing receipts for already converted data. Source association requires no independent validation, field tracing, archive/member link investigation, documentary classification, upstream-lineage reconstruction, representative source lookup, or extra verification stage. Preserve existing metadata where available. Only fix a mapping if the actual row-to-source association is missing. Do not gate accepted conversion output or final assembly on these additional checks. If an old completion gate demands them, use the existing output and map plus conversion coverage to report completion or limitations; do not investigate merely to satisfy the old gate. This supersedes contradictory historical requirements in all repository documents and runtime procedures. No release packaging is part of this run. The shutdown remains in effect until explicit owner resumption.

### Owner direction — finish one source at a time

For the remaining Parquet work, select one incomplete source family at a time. Finish its eligible original-file conversions and companion source associations, then move on. Prioritize sources with ready fixes or the greatest remaining file coverage per focused intervention. Reuse the already collected and censused inputs. Within the selected source, parallelize independent reader repairs and conversion batches where useful and where storage permits. Allow already running work to settle safely, but do not initiate another source family or stage its bulk inputs concurrently. If a genuine external blocker prevents completing the selected source, retain the exact unfinished work and move to the next feasible source; do not repeatedly revisit unchanged evidence.

Keep storage bounded to the selected source and its active batch. Before staging more data, use a brief local filesystem measurement to identify where allocated disk space is actually going (including repository and Git objects, old worktrees, repair workspaces, cache/extractions and map generations on each volume). Report the largest concrete reclaimable categories and bytes; use measurements, not a prolonged investigation. Fetch only the exact required original or archive members on demand. Share a single retained input copy between readers when safe. Do not clone or duplicate the repository, source corpus, or full archive for each repair; copy only the specific necessary code/tests to engineering workspaces. Reuse existing workspaces and repository checkout where appropriate. Stream archive members or extract only needed inputs. Once a source or batch is finished, immediately release disposable extracts, redundant retrievable input copies and obsolete working files under the existing storage authorization. Retain accepted output, source associations, recoverable originals, useful repairs and accounting. Do not discard inputs needed by active work. Do not buy storage.

This source-by-source staging and execution direction supersedes prior cross-source concurrency and the independent-conversion instruction in Q-061. Existing worker ceilings, five-genuine-attempt policy and spending controls remain unchanged. Parallelize only useful work within the currently selected source. Report that source, files remaining, actual conversion results, next source or concrete blocker, and measured storage released. No additional mapping validation or release work is required.

**Source-map storage defect (December 17):** The observed primary volume holds 18 GiB in source-map generations, 56 GiB in master cache, and the data volume holds 68 GiB in inputs. The source-map builder retained superseded generations indefinitely. Apply the reviewed `substancenet_master_map_cleanup.py` routine to the installed builder and prune superseded maps under its existing lock now. Run it from the existing repository with `python3 substancenet_master_map_cleanup.py --work /mnt/substancenet_data/parquet-master/517bfebe48b5ebafe1c6 --install-builder substancenet_master_sources.py`. This narrow patch retains local reader changes and the active map; it removes only known obsolete generated map files. Use the existing same-run reload mechanism if needed for new imports. No separate owner permission is needed for this cleanup/reload within the running authorized run. Release redundant source inputs and caches under existing directions, using retained restoration records, while preserving accepted outputs and genuinely required inputs. Avoid regenerating maps merely for reporting.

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

Persist the 15/5 policy across restarts. Count each distinct returned fix awaiting integration or validation once. At 15 or more switch to **Implement fixes**. At 5 or fewer switch to **Solve blockers**. At 6–14 retain the saved mode, defaulting to Solve blockers if unset. Implement fixes suspends only new independent source investigations. Existing investigations, integration, validation, targeted follow-up, maintenance and eligible conversions continue. Remove a fix after its actual original-task conversion succeeds or it is rejected with a recorded reason. Reject and retain the history of any existing fix concerned solely with now-out-of-scope provenance, field tracing, archive/documentary classification or upstream lineage. Do not execute these fixes or count their rejection as a failed repair. Keep genuine unresolved conversion blockers queued.

Count a repair cycle once if it ran and evidence shows it failed on that specific problem. This includes delegated repairs and scoped retries. Exclude observations, missing prerequisites, shared holds, interruptions and inconclusive results. At five failures preserve history, document evidence in QUESTIONS.md and defer that problem until explicit owner resolution or continuation.

### Progress

Check directions at startup and periodically. Apply changes at safe boundaries. Record the revision received and evidence of application separately. Keep the public activity description current. On each material change, use `record_decision` and write a short `next_action` in plain language for the shell and GitHub. Say what is happening, what is holding up work and what happens next. When engineering or conversion capacity is idle despite unfinished work, explain separately why additional agents or workers would not help and what would let them start. Distinguish returned reports, pending fixes and ready conversions. Report uncertainty honestly. Use the existing reporting cycle without extra model calls. Report family and file gains and actual workers. For each device distinguish verified reclaimable bytes, actual releases and measured free space before and after recovery. Wait locally for active work when no useful decision remains. If all progress requires owner action, record the blocker once and wait without paid polling.
