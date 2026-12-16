# User Overrides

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

[AGENTS.md](AGENTS.md) is the concise current contract. These directions record the owner's applicable decisions; a later scoped direction supersedes an earlier routine procedure. Scientific/source rulings continue within their recorded scope.

The settings table above is an active control interface. Edit and commit its values on GitHub, or use the [owner commands](MASTER.md#owner-commands) on the droplet. Explicit local settings take precedence until `substancenet controls --use-github` clears them; `substancenet controls` shows the source and application state. No JSON editing is required. Budget values are total limits including existing spending. Changing a budget does not start work, create a run, or reset spending.

### Operational ownership

You are responsible for completing this project, including maintaining the infrastructure necessary to do so.

Proactively identify and resolve resource constraints, implementation defects, inefficient execution, and unproductive repetition. Manage both storage devices and available computational resources within existing preservation and spending constraints.

Infrastructure maintenance takes precedence when it materially prevents production advancement. Resource limitations and unresolved shared dependencies are not unsuccessful source-specific repair attempts.

Exercise the authority already granted to you. Develop utilities, modify implementations, delegate work, and revise execution strategies as necessary. Do not require owner intervention for routine engineering or infrastructure decisions that fall within your existing authorization.

Evaluate your performance against advancement toward the final deliverable, not merely execution of individual tasks.

#### Working storage

Keep the Parquet master, indexed source map and required provenance and recovery evidence on disk. Limit restored inputs, intermediate files and extra GitHub working copies to what active work needs. Fetch on demand and release verified disposable copies after their last use. Preserve unique originals, live references, pending repairs, owner edits and referenced Git history. Existing deletion authority is unchanged.

Maintain enough free space on each backing device for parallel work and safe checkpoints. When storage blocks production, address the shared constraint before repeating requests that cannot fit. Report space actually freed on each device and what still limits production.

### Worker utilization and repair backlog — December 15, 2026

**Owner direction:** Apply the following scheduling policy to the current run.
This supersedes earlier repair-backlog and scheduling directions where they
conflict. Existing spending, resource, and data-preservation limits remain
binding.

#### Resource utilization

Make full use of available computational resources by dispatching independent
workers within existing worker and spending limits. Use measured CPU, memory,
disk, and I/O capacity to avoid resource exhaustion.

Keep eligible conversion workers running in both repair modes. Continue
integrating and validating available fixes in both modes.

#### Repair modes and thresholds

Maintain one persistent repair mode:

- **Solve blockers:** Dispatch new, independent repair investigations.
  When the pending-fix count reaches **15 or more**, switch to
  **Implement fixes**.

- **Implement fixes:** Stop dispatching new, independent repair investigations.
  Allow investigations already running to finish. Focus available engineering
  capacity on integrating and validating pending fixes. Permit targeted
  follow-up work needed to complete those fixes. Remain in this mode until
  the pending-fix count reaches **5 or fewer**, then switch to **Solve blockers**.

Between **6 and 14** pending fixes, retain the current mode. Preserve the mode
across reporting cycles and restarts.

If no mode is recorded, begin in **Implement fixes** when there are 15 or more
pending fixes; otherwise begin in **Solve blockers**.

Fifteen is the cutoff for new investigations. Investigations already running
may temporarily increase the backlog beyond fifteen.

#### Pending-fix accounting

A pending fix is a returned repair awaiting integration or validation against
its original failed task. Count each distinct pending fix once. Previously
applied fixes, duplicate reports, and reports containing no proposed fix do
not count.

Remove a fix from the pending count only after successful validation or
explicit rejection with a recorded reason. Rejected fixes leave their
unresolved blockers queued.

Prioritize fixes that unblock the most production work or resolve shared
defects.

#### Acknowledgement and application

Record when this direction was received and when its behavior was applied.
A GitHub reporting commit alone does not demonstrate application.

Include the following in STATUS.md, with supporting detail linked from
MASTER_PROGRESS.md:

- Current repair mode and pending-fix count.
- Active conversion and repair workers.
- Fixes integrated and validated since the previous report.
- Any concrete constraint preventing greater resource use.
- Any failure to apply this policy, its cause, and the corrective action.

If an existing scheduling rule prevents this policy from operating, identify
and correct that rule within the existing authorization and limits.


#### Implementation priority

Apply this scheduling policy before initiating additional source-specific engineering work.

Implement the repair-mode transitions, pending-fix accounting, and worker admission as persistent, deterministic controller behavior rather than relying on repeated model decisions.

Keep eligible conversion work running during implementation. Restore full worker utilization within the authorized resource limits.

Check owner directions periodically and prioritize newly received operational instructions at the next safe execution boundary.

If controller changes require a restart, perform an orderly same-run restart, preserving completed work, active receipts, pending fixes, and accounting records.

Report actual implementation and observed behavior in STATUS.md. Acknowledgement alone does not constitute application.


### Reuse the census and finish the master — December 15, 2026

**Latest owner direction:** Reuse the source material and completed census. Produce the master Parquet interface and a sibling document mapping rows to source documents. The supervisor owns escalation, overall workflow, deployment of deterministic workers and GitHub commits. Delegate ordinary repair attempts to cheaper Sol agents. A child limited by evidence space should receive more working space; an upstream script defect should be repaired centrally. Do not impose additional provenance reconstruction or collection work before converting an identified input.

**Implementation:** The census-wide dispatcher supplies independent source families to one coordinated conversion pool. Conversion runs asynchronously while the supervisor integrates repairs. Returned reports no longer occupy repair execution slots. File progress is computed from the census and existing outcomes. The source map reuses native row ordinals and recorded file/table identities. Original/derived status and upstream gaps remain explicit metadata rather than a physical-conversion gate. Repair resource/model grants stay within the existing monetary allowance and require no additional owner approval.

**Application:** Version `2026-12-15-parquet-master-8` implements this behavior. A GitHub commit records implementation, not droplet activation or completed production data. Same-run update/resume retains all charged spending, reservations and useful output. Current budget values remain under the owner's existing command settings.

### Autonomy and repository rework — December 15, 2026

**Owner direction:** “We need to rework the agent and clean the github. Review the document, and let's get to work.” The supplied handoff requires a clear objective, hard constraints and preferences, effective engineering delegation, retained evidence and original-task outcomes.

**Scope:** Simplify orchestration and active instructions around working components. Use deterministic local programs for routine work, capable agents for concrete engineering problems, and proportionate escalation within approved limits. Routine code repairs, reversible GitHub cleanup, commits and reporting are authorized. Historical procedure against infrastructure redesign does not prohibit this requested rework.

**Acknowledged:** Incorporated into the current agent contract and repository consolidation on December 15, 2026.

**Applied:** Documentation consolidation is recorded here. Runtime application must be reported from the loaded code/control revision and observed behavior; this edit does not claim droplet activation or production advancement.

### Owner interfaces — December 15, 2026

**Direction:** Preserve `STATUS.md`, `QUESTIONS.md` and `OVERRIDES.md` as active interfaces. Status leads with useful approximate census-file processing progress, actual conversion workers and engineering agents, recent useful advancement, blockers, owner action, spending and absolute freshness. Report final master/source-map and package readiness separately. Link granular evidence. Configured workers and duplicate pilot attempts do not establish actual advancement.

Keep stable question IDs, answers and application records. Separate effective directions from history. Report both acknowledgement and actual application. Generated reports and updates preserve owner-written inputs. Agent implementation notes are not owner policy.

**Acknowledged:** Included in the current contract and interface definitions.

**Correction:** The initial rework restored reports but incorrectly required JSON edits for core controls. The owner rejected that interface. The corrected implementation provides one `substancenet` command for status, budgets, workers, pause, resume, stop, update, directions and answers, and applies the Markdown settings table directly. Existing monetary limits remain unchanged by this code repair.

**Applied:** Command and Markdown control support is published with its integration checks. The running system must identify which instruction revision it has read and which behavior has changed. A repository edit alone does not establish droplet activation or runtime application.

### Master scope and scientific decisions

The owner authorized all usable structured collected data, missing-reader implementation, source-native values and interpretation, direct record/field provenance, exact input-table/transformation lineage for existing aggregates, one provenance entry point, and one linked release collection of originals, master, provenance and code. [Scientific contract](protocols/parquet_master_handoff.md)

Collection, census and cleanup are complete. Use the frozen `first-2025-12` evidence and existing restoration records. Preserve private/reference-only dispositions, useful Parquet, immutable receipts and stable identities. Later dataset builders make scientific choices explicitly.

**Application:** These requirements govern the existing master stage. They are not yet all satisfied; the production deliverable remains unfinished.

### Master budget and continuity

The owner authorized initializing `parquet-master-v1` at zero **once**, with **$30 per run and $200 cumulative across master runs**. That initialization has already occurred. Subsequent owner commands and current settings-table edits can change the limits. Preserve charges, unsettled reservations and all historical ledgers. Updates and resume retain the existing task/run identity. Do not copy a historical cleanup allowance or reset this epoch.

The published production checkpoint at **2026-12-15 09:36:18 America/Chicago (15:36:18 UTC)** records $29.3381814 charged, $0.6618186 remaining in the run and zero reservations. The next reservation exceeded that remaining amount, so the run stopped. [Recorded checkpoint](master/first-2025-12/progress.json)

**Application:** The recorded budget stop demonstrates enforcement at that checkpoint. Current droplet activity is not established by this document. This rework does not authorize another paid production run. That restriction concerns paid continuation; ordinary engineering and deterministic work remain authorized. Public deposit is a separate action after a concrete upload-ready package exists.

### Parallel execution and retained findings

The owner requires useful parallel conversion and independent engineering delegation. The current conversion ceiling is eight and repair-agent ceiling is three; actual admission uses measured resources, not one worker per CPU. The supervisor chooses methods and integrates results while shared journals/manifests remain coordinated.

Reuse plans, saved tool results, census evidence, valid receipts and established lineage. A child-tool limitation is an engineering problem. Avoid repeated inspections and whole-corpus verification without a concrete defect. A repair is resolved by its original-task outcome, not by acknowledging a returned report.

**Application:** The existing runtime has pools and retained-result tools. The handoff identifies incomplete repair/adoption integration; those outcomes remain work until evidence records them.

### Continuing source, credential and preservation rulings

Q-001 through Q-044 retain their exact source/use/attribution conditions. Q-045 through Q-053 are resolved operational questions. [Rulings and application records](QUESTIONS.md) remain searchable; do not reopen an answered decision on unchanged evidence.

Use existing private credentials. The existing GitHub credential may serve approved repository and Release operations when it has access. The `da57bab` incident acknowledgement remains in force and does not authorize new credential copies or history rewriting. Preserve incidental credential-bearing originals privately and sanitized derivatives with their separate identities. Preserve the private-storage decision in [Q-053](QUESTIONS.md#q-053--private-storage-destination-for-quarantined-originals).

Keep bulk work on the production volume. Preserve unique originals, active inputs, unintegrated outputs, private evidence, recovery files, owner edits and referenced history. This repository cleanup does not authorize destructive production-data cleanup.

## Superseded and completed directions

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

The [exact previous overrides](docs/history/pre-autonomy-20261215/original-documents/OVERRIDES.md) preserve the original section headings, owner directions and implementation context. Completed census/cleanup orders and prior repair recipes are historical. Their continuing source and preservation rulings remain effective as indexed above. [History index](docs/history/README.md)
