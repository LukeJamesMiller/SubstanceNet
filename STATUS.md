# SubstanceNet status

<!-- substancenet-execution:start -->
## Current execution

Collection sources: selected: 55; Complete with limitations: 38; Complete: 15; Excluded from first version: 1; In progress: 1.

Updated (UTC): 2026-12-12T01:24:29.756120+00:00
State: **complete**. Deterministic tasks: 42 succeeded; 0 failed; 0 blocked; 0 interrupted.

Collection commands, waiting and reporting use **0** model calls.
Total model estimate this run: **$0.0142**. Cumulative project estimate: **$603.7719**.
Git publication: **published**, observed before this report checkpoint.

Task completion describes executable work, not whole-source coverage. See [collection progress](collection_records/PROGRESS.md) for source coverage.

Workers: 0/0 running (auto; ceiling 16).

Worker coordination: idle; reviews 12/12; calls 12; known cost $0.0142; No ready task needs a worker decision..


### Coverage or implementation follow-up

- {"id": "acs-coverage-47c856120577", "row": 47, "kind": "limitation", "task": "ACS: preserve the already collected 2015 inputs; no pre-2017 reconstruction is required. The saved inventory does not contain a 2025 edition.", "reason": "ACS: preserve the already collected 2015 inputs; no pre-2017 reconstruction is required. The saved inventory does not contain a 2025 edition."}
- {"id": "recorded-source-gap-85b503237518", "row": 29, "task": "CMS qies 2025-01-01: CMS catalog label conflicts with the CLIA filename; retain the existing hold.", "reason": "Recorded coverage or access limitation; no repeated broad investigation", "kind": "limitation"}
- {"id": "recorded-source-gap-fe2a9035cc5f", "row": 50, "task": "FCC: saved approved historical catalog ends June 2021. Later historical Form 477 periods are not represented by this inventory; no Broadband Data Collection substitute is selected.", "reason": "Recorded coverage or access limitation; no repeated broad investigation", "kind": "limitation"}

### Implementation work

- blocked: This unchanged development task was already attempted; no new API call was made. Previous result: The bounded development call limit was reached. Incomplete source edits were saved privately and the pre-attempt source files were restored.
<!-- substancenet-execution:end -->

## Earlier reports

[Status before the execution update](docs/history/status-before-execution-1886b4554d95.md). Detailed run records remain in `results/`.

FCC row 50 transfer repair: the approved `9r8r-g7ut` export returned HTTP 200 but ended in `IncompleteRead` after 1,098,907,648 saved bytes on the fifth full-transfer attempt. The private workspace retains the failed responses and receipts. An HTTP/2 transport override now queues one paced attempt per affected edition on the same approved export route, with the existing native CSV profile and Release packaging. The weak gzip ETag and missing length do not establish safe byte-range resumption. Production HTTP/2 negotiation and complete transfer remain unverified; if the new attempt fails, review its private receipt before retrying. No owner action is required now.
