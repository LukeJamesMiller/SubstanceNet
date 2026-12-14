# User Overrides

## Supervisor Settings

| Setting | Value |
|---|---|
| Acknowledged credential incidents | da57bab |

## Instructions

### Current task: autonomous Sol exception recovery (December 14, 2026)

The established parallel Drive worker has saved and retired the bulk data. The remaining task is 115 held tracked files totaling 464,922,513 bytes, plus a release-staging symbolic-link inventory error. The 115 holds report `Tracked path has uncommitted changes; do not retire it`. The known groups are 32 census catalog files, 82 historical repair-workspace files, and one historical handoff document. These are routine technical failures, not owner decisions. Continue the **same** storage task `44f47fb56c17eb047092` using its existing SQLite journal, Drive credentials, published receipts, archive jobs and cumulative spending ledger. Do not restart collection or census, begin a new storage inventory, or repeat finished uploads.

The owner directs the existing Sol supervisor to **reason, inspect actual logs and Git state, correct code, test the affected operation and retry autonomously** until the preservation audit is complete. It must not stop at proposals, ask the owner to execute available shell commands, or require approval for technical fixes. Keep bulk transfers, hashes, Git batching and publication deterministic and parallel under measured CPU, RAM and disk admission. Spend model tokens only on exceptions, hypotheses, code repair and final decisions. Preserve the ability to change methods when the evidence warrants it; do not artificially constrain the supervisor to a rigid series of commands or one-shot script.

Resolve the changed tracked files by comparing their actual local bytes, committed versions, index state and existing off-host receipts. Preserve unique local edits before any deletion. An old Git HEAD blob is **not** preservation of different worktree bytes. The agent may modify the existing preservation gate to support such local differences, provided it records a correct content-specific recovery method, publishes the restoration record and verifies it before retiring the file. Never hard-reset, discard edits, force-push, or use unchecked deletion. For the staging symlink, resolve its target and document whether it was already included in the inventory; do not follow an untrusted or out-of-scope link.

The deterministic worker is `substancenet_storage_finish.py`. If it is idle/blocked, the Sol supervisor should inspect and operate on the existing ledger through its available shell and GitHub publication tools. Do not start a second top-level supervisor while the shared lock is held. Reuse cached verified hashes and content identities, and avoid redundant large scans, full remote downloads and report rewrites. A safe, verified fix may be applied directly to the installed implementation.

The end condition is **zero unresolved in-scope files**, published restoration records for all retired data, a documented disposition for the configured staging root, and matching shell/GitHub completion reports. Report work in progress, actual counts and spending. Escalate only when a genuinely new owner decision, access authorization or spending-cap increase is required; a Git or symlink implementation problem is not an owner question.

### Historical instruction: throughput repair (implemented)

The former per-file Git operations, redundant verification downloads and repeated full-report rewrites were already replaced by the deterministic parallel Drive worker. Do not redo those completed throughput repairs solely because earlier logs mention them.

### Historical task: complete the census (finished)

Complete the native-data census of the closed `first-2025-12` collection. The saved [collection closeout](collection_records/execution/collection-closeout.json) is the collection authority: 55 selected sources, including 15 Complete, 39 Complete with limitations, and one Excluded from first version. Census assessment includes the excluded source and records its disposition; do not represent it as collected data.

Use the installed census runtime and [current launch instructions](CENSUS.md). Inventory retained artifacts and storage locations, describe native tables and fields, report actual time and geography coverage, identify relationships and source contributions, estimate construction/storage requirements, and prepare the next-step and cleanup proposals. Distinguish measured facts, bounded samples, estimates, unknowns, and source limitations.

Do not restart access investigations or collection because historical instructions remain in the repository. Preserve the closed collection, original data, published outputs, private receipts, and cumulative spending ledger. Reuse compatible completed census work. A missing local copy of a verified remote asset is a storage fact, not evidence that it was never collected.

### Execution and repair

Execute established work deterministically in bounded concurrent batches. Continue independent work after a source-specific failure. Use bounded Sol assistance to implement and verify a correction when a census reader fails. Apply an accepted correction and retry the affected work without another owner permission request. Report unresolved failures honestly after the permitted repair effort.

Routine scheduling, parsing, registration, progress reports, and successful batches require no model decision. Runtime arguments and the existing spending ledger set the current time, concurrency, read, and model allowances. Do not reinstate numeric limits from earlier runs. Do not undertake a general infrastructure redesign.

Treat repository synchronization, authentication, dependencies, and parser failures as technical issues. Correct recoverable issues while preserving local edits and history. If a credential is missing, name the required environment variable and the exact private setup step. Never ask for a credential value in a public question or report.

### Reporting

The terminal and GitHub must show the same underlying execution facts: current stage and source/task, active workers, completed and total sources, artifact/table/field counts where established, completed stages, active issues and next actions, limits and spending, and publication state. An unknown total remains unknown. Distinguish work completed locally from work confirmed on GitHub.

Keep `STATUS.md` concise. Publish detailed census progress and findings under `census/first-2025-12/` and retain run reports in `results/`. Record a stop or failure reason separately from any publication failure. Never describe a configured authentication route as verified access before the push check succeeds.

### Validation and scientific scope

Use ordinary data engineering checks: readable files, expected schemas, record counts, identifiers, units, missing values, suppression handling, and provenance. Reuse checks for unchanged inputs and relevant code. Do not require byte-for-byte reconstruction, exhaustive cell comparisons, repeated hashing, repeated whole-source validation, equivalent-format comparisons, historical-version comparisons, or exhaustive publisher inventories.

Preserve native values and source meanings. An explicit source zero remains zero; a missing row, blank, or suppression marker does not imply zero. Keep observation dates, publication dates, and archive capture dates distinct. Unverified metadata remains unverified.

Existing representation decisions remain authorized: read machine-readable originals directly when practical; permit lossless wide Parquet; use county-to-county LEHD flows and scientifically relevant FBI drug observations under their existing rules. Do not rebuild published tables merely to impose another representation. The census describes and assesses retained data; it does not silently choose new scientific filters, defaults, imputations, geographic attribution, or graph edges.

Dataset class implementation follows the census under the existing construction authorization. Construction choices remain explicit parameters until the owner designates base parameters. Preserve the fixed source list and source-specific conditions in the specification and rulings.

### Continuing authorizations and storage

All source-use, attribution, nonendorsement, storage, and other substantive rulings in Q-001 through Q-044 remain binding within their recorded scope. [QUESTIONS.md](QUESTIONS.md) links the exact records. Do not reopen settled permissions on the same evidence. Q-044 accepts the Internet Archive access agreement for all SubstanceNet queries; publisher-specific reuse conditions still apply.

Use existing supplied credentials through the environment. The existing GitHub credential may serve both repository publication and already approved Release uploads when it has the necessary access. A separate token is not required solely because the runtime changed.

The HUD incident acknowledged above remains accepted. It does not require token replacement or history rewriting. This acceptance does not authorize new credential copies. For incidental credentials in downloaded website content, retain the original privately, publish only appropriately sanitized evidence, and preserve separate hashes and accurate provenance under the existing recovery authorization. Never change scientific data values to repair an incidental credential exposure.

Keep bulk processing on the production volume and large data in approved permanent storage. Do not delete unpublished originals, active inputs, unintegrated outputs, required recovery files, or unique evidence. Reclaim redundant processing copies only after integration and verified publication. The census may propose cleanup; it must not delete source data as part of profiling.

### Historical instructions

The [pre-census control archive](docs/history/pre-census-20261212/README.md) preserves the earlier instructions and questions. Completed access, collection, manual-handoff, one-time recovery, and old launcher tasks there are historical, not the current queue. Their substantive rulings continue as stated above. This consolidation supersedes conflicting routine workflow and validation requirements in earlier documents.
