# SubstanceNet execution update

Version: `2026-12-execution-9`

This update divides each unfinished FCC edition into small, resumable download jobs. Multiple workers can collect different ranges from the same edition through one shared worker queue.

## Install and resume

Use [FCC_PARALLEL.md](execution_update/FCC_PARALLEL.md) for the complete stop, install and launch commands. The update must be installed after the current run stops. Its installer backs up replaced execution files and preserves the existing supervisor, credentials, spending ledger and task receipts.

Upgrading from execution-6, execution-7 or execution-8 does not require another Git pull or a repeated FCC preparation command. The normal launch prepares the range plans automatically.

## How the smaller jobs work

1. A short planning phase reuses completed response pages, freezes their last publisher cursor and queries the remaining numeric record bounds. It runs through the same bounded executor, with no model calls.
2. The queue receives disjoint ranges of the native numeric `logrecno` field. The normal width is 200,000; a normal dense range takes about four 50,000-record pages plus an exhaustion check. Null identifiers have a separate partition. For a different approved schema without the numeric field, the fallback partitions the exact state values returned by the publisher.
3. Each command handles at most five API responses. An unfinished command checkpoints its cursor, releases its worker slot and returns to the queue. This is a checkpoint, not a failed task. A worker can then take another ready job.
4. Each edition has a final bundling/upload task that depends on all its range jobs. Ready finalizers and registrations receive priority. Other editions continue while completed editions upload and register. Existing publication-dependent cleanup reclaims their processing copies.

The completed prefix is excluded on the server from every new range. Ranges use half-open numeric bounds. Within each range, pagination still follows the publisher's opaque `:id` ordering. IDs are never compared lexically in Python. Page files and receipts remain reusable after stopping or restarting.

Source fields and values remain unchanged. Missing or nonstandard source geography is recorded in page quality counts rather than discarded. The final edition check reconciles its retained prefix and completed partitions to the source count and metadata identity. It does not redownload completed pages or compare source versions.

## Workers, space and cost

`--workers auto` selects concurrency within `--max-workers` and the measured CPU, RAM and disk limits. The launch example uses a ceiling of 16; this is a ceiling, not a promise that 16 workers will fit. The existing CPU policy permits up to two I/O workers per effective CPU. Actual concurrency also depends on RAM, disk and publisher cooldowns.

A five-response download slice reserves 512 MB of additional disk growth. Edition bundling retains its separate 12 GB reservation. The downloader also tracks per-edition page storage and future bundle space. The default production reserve remains 5 GB; the root/repository reserve remains 1 GB. No new worker starts unless its measured requirements fit.

All jobs share the global worker pool. There are no per-edition worker pools multiplying the configured ceiling. Shared publisher cooldowns and per-edition request spacing remain active, while network requests can overlap.

The coordinator receives compact workload and capacity summaries and can recommend worker counts within these limits. Ordinary range downloads, checkpoint handling and publication remain deterministic. Coordination and repairs share the existing run and project API limits. No new credential is required.

Task counts will increase because each FCC edition now contains many small jobs. Those counts do not represent additional sources or a wider collection scope. Each edition is registered only when its full collection is complete.

## Validation and references

See [VALIDATION.md](execution_update/VALIDATION.md) and `TEST_RESULTS.txt` for the concise verification result. Offline tests cover range coverage, prefix reuse, interruption recovery, concurrent workers, fair checkpoint dispatch, finalization dependencies and installation upgrades. Small public metadata and two-record queries verified the numeric route; production throughput remains dependent on the FCC service.

Primary API references: [Socrata Number datatype](https://dev.socrata.com/docs/datatypes/number.html), [system fields](https://dev.socrata.com/docs/system-fields.html) and [WHERE clauses](https://dev.socrata.com/docs/queries/where.html).
