# User Overrides

## Supervisor Settings

| Setting | Value |
|---|---|
| Acknowledged credential incidents | da57bab |

## Instructions

### Current task: finish storage cleanup efficiently

The census is complete. Finish the authorized storage cleanup using the existing ledger and completed preservation work. This direction supersedes earlier census-task and cleanup-method instructions where they would restart completed work or require redundant processing.

At the next agent decision, repair the throughput bottleneck in the supplied storage helper and its batch worker before starting another large operation. The helper is code the agent may optimize; its current per-file procedure is not an immutable requirement. Apply the repair and continue execution rather than returning a proposal or waiting for another permission request.

Reuse validated content identities and published restoration receipts while their recorded local file identity and durable remote object identity remain valid. Establish missing content identity once. Recheck unchanged local file identity immediately before removal. Do not repeat full-content hashing or downloads merely because preparation and deletion are separate steps, and do not compare historical dataset versions.

Batch Git tree/index reads and index updates. Replace per-file Git subprocess chains and repeated blob reads with batch operations or cached results. Use indexed ledger lookups and batch durable deletion intents and results while retaining recovery after interruption. Run independent verification and transfer work concurrently when actual memory and storage throughput support it. Deterministic work does not need a model call per file.

Keep the existing inventory, receipts, file dispositions and completed deletions. Preserve compatibility with the running launcher's helper API and ledger schema. Save the repair so a later resume does not silently restore the slow worker. Resume remaining work from its checkpoints.

A recoverable saved copy and a published restoration mapping remain prerequisites for deleting a local file. Existing rules for private material, credentials, active work and spending continue to apply. Report the actual change applied, the current operation, files and bytes completed and remaining, and measured throughput from completed batches. Keep progress descriptions consistent with the live counters.

#### Observed cleanup bottleneck and publication collision

The 2026-12-14T01:37:58Z terminal report shows heartbeat publication failing because Git's index.lock already exists while the cleanup worker continues deleting files. The published helper still performs one update-index operation per tracked deletion and separate database commits for each file. Git metadata caching alone has not completed the requested throughput repair.

At the next agent decision, finish batching Git index updates and durable journal operations. Coordinate index-changing cleanup operations with report publication; independent verification and transfer work may run concurrently. Handle a busy index through coordinated scheduling and retry. Remove a lock file only if its owner has been checked and the lock is established to be stale.

Resume the same ledger and remaining work. Make reports show the actual active worker count and operation, the current counters, measured throughput, and the last successful publication separately from any pending publication failure. Generate remaining-work prose from the same counter snapshot instead of retaining an obsolete sentence. A busy publication must not be described as a current successful publication.

### Current task: complete the census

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
