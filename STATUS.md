# SubstanceNet status

<!-- substancenet-census:start -->
## Current census

Updated (UTC): 2026-12-12T18:11:15.841085+00:00
State: **failed**. Stage: **preparation — preparation**.
Sources assessed: **0/0**; inventoried: 0/0; data-bearing sources profiled: 0/0.
Failed: 0; blocked: 0; finished stages: 0/6.
Current work: Census execution failed; saved findings and checkpoints are retained.
Active workers: 0/1. Last useful progress: 2026-12-12T18:11:14.530655+00:00.
Repair supervisor: preparing; packets 0/3; model calls 0/40. Repair supervision initializes after repository and collection checks.
GitHub: pending; last confirmed checkpoint before this report: none at none.
[Current work, every source and issues](census/first-2025-12/PROGRESS.md) · [Census report](census/first-2025-12/REPORT.md) · [Machine-readable progress](census/first-2025-12/progress.json)
Collection remains closed; its recorded dispositions below are unchanged.
<!-- substancenet-census:end -->


<!-- substancenet-execution:start -->
## Current execution

Collection sources: selected: 55; Complete with limitations: 39; Complete: 15; Excluded from first version: 1.

Updated (UTC): 2026-12-12T16:51:43.653780+00:00
State: **complete**. Deterministic tasks: 6 succeeded; 0 running; 0 pending; 0 failed; 0 blocked; 0 interrupted.

Collection commands, waiting and reporting use **0** model calls.
Total model estimate this run: **$0.0000**. Cumulative project estimate: **$603.7719**.
Git publication: **published**, observed before this report checkpoint.

Task completion describes executable work, not whole-source coverage. See [collection progress](collection_records/PROGRESS.md) for source coverage.

Collection: **closed**. Remaining rows: none.

<!-- substancenet-execution:end -->

## Earlier reports

[Status before the execution update](docs/history/status-before-execution-1886b4554d95.md). Detailed run records remain in `results/`.

FCC row 50 transfer repair: the approved `9r8r-g7ut` export returned HTTP 200 but ended in `IncompleteRead` after 1,098,907,648 saved bytes on the fifth full-transfer attempt. The private workspace retains the failed responses and receipts. An HTTP/2 transport override now queues one paced attempt per affected edition on the same approved export route, with the existing native CSV profile and Release packaging. The weak gzip ETag and missing length do not establish safe byte-range resumption. Production HTTP/2 negotiation and complete transfer remain unverified; if the new attempt fails, review its private receipt before retrying. No owner action is required now.
