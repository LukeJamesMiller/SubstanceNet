# Census v10 runtime review

Release: `2026-12-census-10`. Evidence contract: `census-metadata-1`.

## Corrected work that did not serve the census

| Problem | v10 behavior |
|---|---|
| Native profiling streamed complete tables even when retained manifests and dictionaries already described them. | Reuse recorded schemas, counts, partitions, units and coverage. Inspect a payload for a specific unanswered census question. |
| Schema enrichment and catalog access performed repeated work for individual fields and records. | Normalize and deduplicate schemas before enrichment; aggregate ordinary metadata in memory and write coarse, durable catalogs. |
| Completed work could be invalidated by the new runtime contract. | Validate input identity and completion, then adapt compatible v9 receipts through a small envelope overlay. Preserve the original catalog without rewriting or copying its contents. |
| An old activated reader could restore exhaustive v9 behavior after installation. | Keep old bundles as diagnostic evidence. Only a bundle bound to the current runtime and metadata helper can become active. |
| A final report was withheld while one or two sources ran. | Publish a provisional source overview while profiling continues. Completed evidence remains visible during a later repair or owner-decision hold. |
| A repaired source could remain lost between retry queues. | Reconcile retry state after every completion and retain every unresolved source in the supervisor summary. A successful focused check alone does not close its production failure. |
| A continuously busy worker never qualified as stalled. | Diagnose both absent progress and sustained expensive progress using existing observations. No new total source deadline is introduced. |
| Representation estimates treated partitions or evidence IDs as separate workloads. | Reuse existing measurements and group by source, physical format, ordered type/layout, column count and grain. Refine only an incomplete or measurably unstable primary sample. |
| Reaching a TAR member could decompress a whole sequential archive before sample accounting. | Keep the recorded native representation and disclose unknown conversion size unless an existing extracted copy, seek index or measurement supports bounded access. |
| CMS JSONL uses ordered header/record arrays, while the estimator assumed JSON objects. | Honor explicitly recorded ordered-array semantics and validate the sample against the declared field order. |
| Transport strings could be presented as proven logical types. | Preserve storage, native, physical, logical and semantic type evidence separately. Unresolved logical types stay unresolved. |
| Documentary response files were treated as scientific tables. | Use specific recorded roles and known documentary names. Unknown formats and real SQL/data files retain their obligations. |
| Technical retry notices accumulated as owner questions. | Keep technical repair work in progress/issues; preserve genuine owner decisions and resolve obsolete repair/credential questions when evidence supports resolution. |

## Boundaries retained

There is no default total census duration, profile-read allowance, metadata-document size limit, model-call count, repair-packet count or repair-assignment lifetime. The existing spending ledger and configurable launch/project dollar allowances remain active. Existing owner settings are preserved and can deliberately impose limits.

Workers are admitted from available work and observed memory, with a configurable default maximum of eight and no CPU-core cap. Workers run in separate processes so their working memory is released at exit. Memory pressure remains an operating constraint; the runtime can hold admission or request a smaller-memory worker implementation.

Targeted inspection, encoding estimates, model requests, tool buffers, reporting pages and individual shell operations have disclosed working bounds. The full parameter table is in `CENSUS.md`; live settings are in `LIVE_CONTROLS.md`. A sample is never converted into an exact full-table measurement. Probe failure or explicit allowance exhaustion remains visible.

The repair agent can change supported reader, metadata, analysis, measurement and helper code and install private Python dependencies. It cannot hot-replace the running supervisor, publisher or memory controller. Such changes require a runtime update. Unavailable credentials, new acquisitions beyond the closed collection and genuinely missing scientific choices remain explicit dependencies.

Cleanup of source data remains a proposal. Runtime cleanup preserves active and referenced catalogs, including older catalogs reused through the v10 envelope. Source receipts, owner instructions, credentials and spending history are not reset by installation.

## Production status

This review concerns the delivered update. The Droplet runs its installed version until the owner stops it and installs v10. Local fixtures verify behavior; they do not establish a full-collection completion time. `VERIFICATION.md` records the tested cases and the remaining environment limitation.
