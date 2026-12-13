# v12 runtime trap audit

## Corrected paths

| Prior failure mode | Current behavior | Verification |
|---|---|---|
| One final-analysis child holds the rest of the workflow | Independently ready measurement groups and catalogs share parent admission | Full workflow and task-overlap fixtures |
| Repair begins only after an entire analysis pass ends | Durable failure event reaches the repair pump while other jobs continue | Real subprocess overlap test and coordinator regression |
| Successful groups repeat after a repair | Per-group receipts and individual successful samples are reused | Measurement relaunch and refinement-failure tests |
| Catalog export repeats expensive shared-value decoding | One-pass mapping iteration and bounded serialization | Shared-schema scale benchmark and writer profile |
| Final assembly rescans and rehashes all catalog content | Immutable job receipts retain write-time hashes | Hash-reread rejection test |
| A repair activates before a failed future is collected, then disappears | Restart intent survives the old invocation's return | Deterministic activation-race regression |
| Small library-import allowance causes an unnecessary software repair | Parent learns and retries a larger safe grant first | Memory-pressure and real Parquet subprocess checks |
| Newly read prose is reported as applied | Separate instruction review and actual method-selection acknowledgment | Owner lifecycle tests |
| A missing output remains marked complete because inputs did not change | A fresh planner can invalidate only that output | Missing/corrupt-output reuse tests |
| Worker and parent buy duplicate repairs for the same failure | Work/input/binding/diagnostic identity coalesces the event | Shared-cause and overlap tests |
| Updated numeric controls cannot reactivate a settled failure | New explicit owner revision participates in diagnostic identity | Control-revision regression |
| Publication errors always become owner questions | Technical publication errors enter repair; actual authentication dependencies become questions | Publication routing tests |
| Completed preparation hides running source work in status | Source worker activity participates in stage state | Stage display regression |

## Deliberate boundaries

Owner spending ceilings, explicit positive limits, pause/stop, evidence integrity, collection closure, source preservation and confirmed-publication requirements remain enforced. The agent may revise operational methods within those boundaries. It cannot declare an unresolved source complete, waive an explicit budget or turn a sample into a full-data measurement.

No default lifetime repair-call, packet, duration or aggregate profile-read cutoff is introduced. Initial memory requests are growable estimates. The complete parameter table is in `CENSUS.md`.

Source data cleanup remains a proposal. Automatic runtime cleanup is limited to verified unreferenced intermediate catalogs after successful publication. Active receipts and dependency chains are retained.
