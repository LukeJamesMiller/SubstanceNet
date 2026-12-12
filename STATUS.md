# SubstanceNet status

<!-- substancenet-execution:start -->
## Current execution

Collection sources: selected: 55; Complete with limitations: 37; Complete: 15; Excluded from first version: 1; Blocked: 1; In progress: 1.

Updated (UTC): 2026-12-12T16:49:40.092373+00:00
State: **running**. Deterministic tasks: 4 succeeded; 0 running; 0 pending; 1 failed; 1 blocked; 0 interrupted.

Collection commands, waiting and reporting use **0** model calls.
Total model estimate this run: **$0.0000**. Cumulative project estimate: **$603.7719**.
Git publication: **pending**, observed before this report checkpoint.

Task completion describes executable work, not whole-source coverage. See [collection progress](collection_records/PROGRESS.md) for source coverage.

Collection: **incomplete**. Remaining rows: 29, 43.

### Remaining executable work

- **row-29** (failed): RuntimeError: Existing GitHub credential is absent from this process environment
- **row-43** (blocked): Verified accessible CHAS editions still require the listed transfer or schema repair.
<!-- substancenet-execution:end -->

## Earlier reports

[Status before the execution update](docs/history/status-before-execution-1886b4554d95.md). Detailed run records remain in `results/`.

FCC row 50 transfer repair: the approved `9r8r-g7ut` export returned HTTP 200 but ended in `IncompleteRead` after 1,098,907,648 saved bytes on the fifth full-transfer attempt. The private workspace retains the failed responses and receipts. An HTTP/2 transport override now queues one paced attempt per affected edition on the same approved export route, with the existing native CSV profile and Release packaging. The weak gzip ETag and missing length do not establish safe byte-range resumption. Production HTTP/2 negotiation and complete transfer remain unverified; if the new attempt fails, review its private receipt before retrying. No owner action is required now.
