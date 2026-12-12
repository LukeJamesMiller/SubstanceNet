# SubstanceNet status

<!-- substancenet-execution:start -->
## Collection completion

Updated (UTC): 2026-12-12T16:13:51Z

Collection: **incomplete**. Five source gaps remain: **26, 27, 29, 37 and 43**. Selected sources: **55**; complete: **15**; complete with limitations: **35**; in progress: **5**; excluded: **0**.

The execution-12 completion update is published. **The production completion run has not started.** [Install and launch instructions](https://github.com/LukeJamesMiller/SubstanceNet/blob/execution-update-20261210/runtime_updates/execution_20261210/README.md).

The previous execution run completed all **42 tasks** successfully. That task count did not establish full source coverage. Its reported model estimate was **$0.0142**, and the cumulative project estimate was **$603.7719**. The new finite completion pass uses **0 model calls**.

### Remaining work

- **26 — NPPES:** attempt actual historical CMS/NBER raw-original routes. Exclusions require registered access or suitability evidence.
- **27 — HRSA:** register all 11 recovered originals as undated evidence; preserve the verified October 15, 2024 observations.
- **29 — CMS QIES:** collect Q1 2025 through the identified official API edition, resolving the catalog filename conflict.
- **37 — SAIPE:** collect the 2025 national file released December 10, 2026.
- **43 — CHAS:** collect four verified accessible county ZIP editions.
- **56 — LEHD:** reconcile the stale description with the already registered 4,764 originals and 48 county tables for 2017–2024.

After launch, shell activity updates every 30 seconds. GitHub updates every five minutes and after completed batches. Acquisition, local execution and publication failures remain explicit; they cannot silently become exclusions.

[Source progress](collection_records/PROGRESS.md) · [Completion queue and evidence](collection_records/execution/completion-20261212/README.md) · [Machine-readable closeout](collection_records/execution/collection-closeout.json)

The census starts after the remaining collection decisions are resolved and published.
<!-- substancenet-execution:end -->

## Earlier reports

[Status before the execution update](docs/history/status-before-execution-1886b4554d95.md). Detailed run records remain in `results/`.

FCC row 50 transfer repair: the approved `9r8r-g7ut` export returned HTTP 200 but ended in `IncompleteRead` after 1,098,907,648 saved bytes on the fifth full-transfer attempt. The private workspace retains the failed responses and receipts. An HTTP/2 transport override now queues one paced attempt per affected edition on the same approved export route, with the existing native CSV profile and Release packaging. The weak gzip ETag and missing length do not establish safe byte-range resumption. Production HTTP/2 negotiation and complete transfer remain unverified; if the new attempt fails, review its private receipt before retrying. No owner action is required now.
