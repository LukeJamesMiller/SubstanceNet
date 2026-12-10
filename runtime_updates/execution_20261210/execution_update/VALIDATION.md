# Execution update validation

Date: December 10, 2026. Version: `2026-12-execution-2`.

## Result

**151 offline tests passed.** The complete output is in `TEST_RESULTS.txt` at the package root. Tests ran with Python 3.12 and PyArrow 20.0.0.

The tests use temporary repositories, temporary copies of the existing budget ledger implementation, fixture files, virtual browser pages and mocked API responses. No paid model requests, live CDC queries, bulk publisher transfers or GitHub Release writes were made during testing.

## Repair regression checks

- Both real failing WONDER exports (2022 July–August and 2023 September–October) parsed all 6,284 rows each and preserved their source fields through Parquet write/read. Middlesex County, CT (August 2022), and Tolland County, CT (October 2023), use `Not Available` for population, rate and confidence intervals.
- The source fixture preserves `Not Applicable`, `Not Available`, zero counts and suppression separately. Unexpected contents still raise a contextual error.
- Repairs start while an independent private task is active and queued work remains. Checkout mutation and publication are excluded during repair.
- Restart preserves 98 successful task receipts. Only the WONDER parsing recipe revision changes in this update.
- Unchanged failures, unsuccessful repairs, uncommitted corrections and false completion claims do not trigger command retries.
- Shared causes are deduplicated across batches and launches; the three-packet limit, disabled-model gates, transport holds and changed-revision eligibility are covered.
- Unselected failure causes remain eligible after another packet, including when no private commands are active.

## Covered behavior

- Parallel deterministic execution with no model client or API key.
- Successful-task reuse, dependency invalidation, failed-task isolation, cancellation and bounded timeouts.
- Existing spending history, model-call limits, unknown-charge handling and absence of a coordinator model.
- Failed development edits preserved privately with exact pre-attempt source restored.
- Committed plan admission, stable task overrides, source-specific resource locks and serialized registration.
- Scoped Git commits, publication batching, outage cooldown, timeout after actual remote acceptance, and independent processing after publication failure.
- Live short status, previous-status archival, owner-authorized historical closure, and separate reporting of excluded sources.
- New installer preservation of old supervisor patches and ledger; backups, rollback, idempotence and held-lock rejection.
- WONDER zero/suppression preservation, D77 agreement capture, persistent 429 cooldown and per-query registration.
- FBI relevant-record joins, unit preservation, bounded transient retry and shared denial holds.
- LEHD county aggregation, source-vintage identifiers, separate job types and main/aux handling.
- CMS native profiles, prior-transfer recovery and removal of the obsolete permanent throttle hold.
- ACS native readers, pooled periods, E/M separation, source markers, resumed HTTP 206 transfers, safe HTTP 200 restart, and metadata-only source closure.
- FCC edition selection, native-file handling and ordered large-asset splitting.
- Reclamation only after committed integration and confirmed publication, preserving receipts and unique/unregistered data.

## Queue verification

The original execution source plan was built against the fetched SubstanceNet inventories and manifests. It validated **998 executable tasks**, counting preparation and registration separately. This is a queue count, not a count of completed sources or actual publisher requests. Source counts remain based on manifests and approved inventories.

The remaining static limitations are the CMS January 2025 catalog/filename conflict, saved FCC coverage ending June 2021, and the lack of a 2025 ACS edition in the saved inventory. The unneeded 2015 ACS staging is retained.

## Limits of this verification

The Droplet runtime was not changed from this chat. Live D77 form compatibility and present publisher availability must be observed when the installed workflows run. New source formats can produce a concrete exception even when fixtures pass. Source adapters preserve the result and let independent work continue.

The package implements execution and source workflows. It schedules bounded implementation work for the remaining HRSA targets and the SubstanceNet class; it does not represent the full dataset class as already completed.
