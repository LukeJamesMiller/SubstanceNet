# Execution update validation

Date: December 10, 2026. Version: `2026-12-execution-3`.

## Result

**216 offline tests passed, with zero skipped tests.** The complete output is in `TEST_RESULTS.txt` at the package root. Tests ran with Python 3.12, PyArrow 20.0.0, OpenAI SDK 3.62.2 and Pydantic 2.14.4.

The tests use temporary repositories, temporary copies of the existing budget ledger implementation, fixture files, virtual browser pages and mocked API responses. No paid model requests, live CDC queries, bulk publisher transfers or GitHub Release writes were made during testing.

## API and D77 recovery regression checks

- Real SDK objects reproduce the original `async_` serialization defect. Public API-name serialization produces `async` or omits it when null/unset, preserving explicit false and true.
- A local HTTP test transport verifies the actual second request after a tool call, including reasoning content, encrypted reasoning, tool IDs and assistant phase. No live API request is made.
- An API 400 rejects its charge reservation, pauses further model calls in the same run, and leaves independent deterministic work active. A later distinct source failure consumes no additional packet.
- Only legacy attempts blocked by the confirmed `input[n].async_` error receive one automatic upgrade retry. Original attempt records, private recovery edits and spending history remain. Current-protocol failures do not reopen automatically.
- The user-provided D77 diagnostic identified the existing validator's death-marker assertion on a 13-column 2017 export containing `Missing` and `Suppressed`. The actual private export was not transferred into this workspace. Fixtures reproduce that exact schema and marker condition.
- Tests exercise the real WONDER Control and collector functions using bundled exact source fixtures. Recovery validates the saved original without a publisher request, preserves original receipt/error bytes, records provenance, retains pacing and unrelated successes, and survives interruption before ledger persistence.
- Fresh D77 collection accepts literal `Missing`; malformed, partial, altered or differently scoped attempts remain held. D176 behavior is unchanged.
- WONDER derivative recovery holds do not consume repair packets; primary validation failures remain eligible.

## Source recovery regression checks

- Release creation targets the verified remote `main` commit even while local checkpoints are queued. Existing drafts and assets are reused. Lost create responses and duplicate-asset responses reconcile once; other HTTP 422 errors are not blindly repeated. Error receipts preserve status, route, field, code and request ID while omitting raw payloads and credentials.
- The old Release transport discarded error bodies. Its 40 observed HTTP 422 failures therefore do not prove one cause for every request. The local-unpublished-target defect is confirmed in code and corrected; live recovery remains to be observed.
- FBI fixtures reproduce the user-supplied KY/, ND/ and NE-2018/ member layouts without a README. Tests retain every native observation through missing or ambiguous property/incident/agency/type/unit context, including literal zero, empty quantity, unknown units, duplicate native IDs and unparsed dates. Context is nullable and flagged, not guessed. Missing or ambiguous native drug tables remain explicit errors.
- The observed ACS 2017 TAR contains state ZIPs; 2018–2020 ZIPs store state ZIP members. Four 4-KiB publisher header reads confirmed those layouts; no whole archive was downloaded. Regression fixtures exercise all four editions, separate E/M matching, nested provenance and standalone readers. Directory-only access reads under 100 KB from a fixture containing over 2 MB of data.
- FCC tests exercise the existing collector with offline interrupted HTTP streams. They cover full-GET recovery without Range, preserved failed bytes/receipts, the durable three-attempt cap, completed-file reuse, permanent denial, cooldown expiration and disk reserve. A stale profile cannot be reused for a replacement response.
- Source preparation revisions change only for corrected adapters; unrelated WONDER parsing and registration revisions remain stable. Dependent registrations become eligible through their changed prerequisites. Registered sources and valid completed private receipts are reused.

## Earlier repair regression checks

- Both real failing WONDER exports (2022 July–August and 2023 September–October) parsed all 6,284 rows each and preserved their source fields through Parquet write/read. Middlesex County, CT (August 2022), and Tolland County, CT (October 2023), use `Not Available` for population, rate and confidence intervals.
- The source fixture preserves `Not Applicable`, `Not Available`, zero counts and suppression separately. Unexpected contents still raise a contextual error.
- Repairs start while an independent private task is active and queued work remains. Checkout mutation and publication are excluded during repair.
- The earlier monthly-parser regression verified preservation of 98 successful task receipts while reopening only corrected monthly batches.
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

The Droplet runtime and its private saved D77 export were not changed from this chat. Installation and local recovery occur when the user restarts the updated runtime. Live D77 form compatibility and present publisher availability must be observed when the installed workflows run. New source formats can produce a concrete exception even when fixtures pass. Source adapters preserve the result and let independent work continue.

The package implements execution and source workflows. It schedules bounded implementation work for the remaining HRSA targets and the SubstanceNet class; it does not represent the full dataset class as already completed.
