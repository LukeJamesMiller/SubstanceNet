# FCC fixed batching

Version: `2026-12-execution-11`.

The execution-10 batching layout is unchanged:

- Five fixed groups per unfinished FCC edition, giving 25 download tasks for five editions.
- Existing immutable partition plans and `pNNNN` checkpoint directories remain intact.
- Each invocation processes up to 100 responses and yields within the existing 512 MB disk-growth allowance.
- Completed partitions are skipped. Partial partitions continue from their saved cursor.
- Batch and partition locks prevent overlapping execution of the same work.
- Publication waits for all batches of the edition, then registration uses the existing pipeline.

The global worker pool and RAM admission checks still determine concurrency. Batching reduces process and scheduler overhead; it does not reduce the underlying request count.

Execution-11 adds timeout recovery and failure visibility. Requests now use a 600-second socket timeout. A timeout-exhausted request receives one additional bounded four-attempt window after its saved five-minute cooldown. Repeated timeouts after that window are eligible for model repair. Request histories and successful pages are retained.

Use the download, stop, install and resume commands in `README.md`. The resume command includes `--retry-failed` and retains enabled development and repairs within the existing budget.
