# Execution update validation

Date: December 10, 2026. Version: `2026-12-execution-6`.

## Result

**340 offline tests passed, with zero skipped tests.**

The complete offline test output is in `TEST_RESULTS.txt` at the package root. Tests use Python 3.12, PyArrow 20.0.0, OpenAI SDK 3.62.2 and Pydantic 2.14.4.

The tests use temporary repositories, temporary copies of the existing budget ledger implementation, fixture files, virtual browser pages and mocked API responses. No paid model requests, live CDC queries, bulk publisher transfers or GitHub Release writes were made during testing.

## FCC paginated recovery checks

- The reported full-export HTTP 200 response ended in curl error 56 after 417,066,946 bytes. This is an incomplete transport, not a completed source or evidence that the table is unavailable.
- Tiny anonymous requests to the public SODA2 endpoint returned the June 2017 edition's 70,168,830-record count and all 17 source fields. Two consecutive two-row pages matched one ordered four-row response. An actual new-client request returned two rows after a transient metadata HTTP 503 was retried. No app token was supplied.
- Fixtures preserve the actual metadata and tiny JSON responses. Socrata's `:id` is treated as an opaque row identifier ordered by the server, without an incorrect Python lexical comparison. Each next query uses the previous completed page's last identifier.
- Tests exercise unchanged JSON storage, nulls, omitted fields, blank values, separate provider/block observations, page checkpoints, interruption around a saved receipt, missing-page-only resume, source revision changes, duplicate boundaries, changed final count, and completed acquisition reuse without a network request.
- Truncated gzip and JSON responses count as failed attempts before any completion receipt is written. Per-request consecutive failure limits and publisher cooldowns survive restart. A successful metadata check resets consecutive failures without imposing a lifetime cap on successful resume checks. Denial, malformed identifiers, disk reserve and bounded response sizes remain distinct diagnostics.
- Page bundling uses the saved gzip responses, records hashes during the necessary write, and reuses completed bundle receipts. Tests cover bounded bundles, interruption around a final rename, complete source registration, source-specific provenance, and post-publication cleanup eligibility. An incomplete page set cannot satisfy source completion.
- Offline preparation removes only the exact known HTTP/2 task overrides, preserves custom overrides and unrelated work, checks both run and FCC worker locks, and recovers an interrupted scoped commit. Completed current, legacy and HTTP/2-wrapper bulk originals remain eligible for reuse before any API request.
- Curl network failures are classified as transport holds without model repair. Disk-write, memory, size and parser errors retain separate handling. The FCC task IDs remain stable, while the new preparation revision makes the corrected failures eligible on the next launch. Other source revisions do not change for this FCC update.

Primary route references: [FCC metadata](https://opendata.fcc.gov/api/views/9r8r-g7ut), [public JSON endpoint](https://opendata.fcc.gov/resource/9r8r-g7ut.json), [Socrata application tokens](https://dev.socrata.com/docs/app-tokens.html), and [system fields](https://dev.socrata.com/docs/system-fields.html). Live checks establish route behavior from the validation environment, not completion or guaranteed availability from the Droplet.

## Nonzero starter asset and status regression checks

- The user supplied the full terminal failure: `Release asset is not an empty failed upload; existing asset is preserved`, exit 1 after 20.654 seconds. Read-only GitHub metadata confirmed asset 861081964, `ca_od_main_JT00_2021.csv.gz`, state `starter`, size 90,408,519, digest null, in draft Release 476909708. The other 42 listed assets were uploaded. The zero-size recovery guard was the exact cause.
- A regression fixture reproduces the reported nonzero size and absent digest without allocating or downloading the 90 MB source file. Recovery confirms the same incomplete asset, journals its reported size, deletes it once and uploads the saved local fixture once. A lost DELETE response is reconciled through the asset inventory.
- Completed assets, digest-bearing starters, invalid identities, and changing metadata are preserved. An asset that finishes during reconciliation is reused. Existing journal identities and bounded deletion counts survive restart.
- Status regressions use long progress tails ending with an exception. The terminal display, public status and workflow status retain the error; exit codes and full-log locations are available. Markdown summaries prioritize failures and blocked tasks before applying display limits, including a regression with 45 earlier pending tasks. JSON status remains unchanged and credentials remain redacted.
- The Release preparation revision advances while the FBI parsing revision, base collection revision and registration revisions remain unchanged. Saved processing and registered data retain their reuse paths.

## Earlier D77 timeout and preparation regression checks

- The user reported a completed annual D77 recovery followed by a terminal timeout in the January–June monthly export. The old recovery helper only accepted validation-stage originals, so subsequent queries repeated a shared hold. The timeout does not establish the publisher's underlying cause.
- The helper accepts only a terminal matching D77 attempt with the expected query controls, agreement provenance and collector revision. It preserves existing receipts, errors and partial downloads, records resolution, and releases only the matching active claim.
- Exact-query history permits at most two eligible attempts across restarts. HTTP 400 query rejection is not retried unchanged; HTTP 401/403 and conflicting completed evidence remain held. Exhaustion clears the matched claim so another query can run.
- A saved 429 timeout reconstructs its cooldown once. Pacing, unrelated successes, query scope and suppressed data remain unchanged.
- Offline preparation uses the actual collector validator and real temporary Git repositories. Tests cover both locks, a commit containing only the plan, protection of completed/staged/failed queries and annual/D176 jobs, unrelated work preservation, idempotence, and journal recovery after an interrupted commit.
- The original timeout is reconciled before the old date window changes. Pending monthly windows preserve exact month coverage and use unique identifiers. Task fingerprints reject a changed query under the WONDER lock before any publisher request.

## Earlier API and D77 recovery regression checks

- Real SDK objects reproduce the original `async_` serialization defect. Public API-name serialization produces `async` or omits it when null/unset, preserving explicit false and true.
- A local HTTP test transport verifies the actual second request after a tool call, including reasoning content, encrypted reasoning, tool IDs and assistant phase. No live API request is made.
- An API 400 rejects its charge reservation, pauses further model calls in the same run, and leaves independent deterministic work active. A later distinct source failure consumes no additional packet.
- Only legacy attempts blocked by the confirmed `input[n].async_` error receive one automatic upgrade retry. Original attempt records, private recovery edits and spending history remain. Current-protocol failures do not reopen automatically.
- The user-provided D77 diagnostic identified the existing validator's death-marker assertion on a 13-column 2017 export containing `Missing` and `Suppressed`. The actual private export was not transferred into this workspace. Fixtures reproduce that exact schema and marker condition.
- Tests exercise the real WONDER Control and collector functions using bundled exact source fixtures. Recovery validates the saved original without a publisher request, preserves original receipt/error bytes, records provenance, retains pacing and unrelated successes, and survives interruption before ledger persistence.
- Fresh D77 collection accepts literal `Missing`; malformed, partial, altered or differently scoped attempts remain held. D176 behavior is unchanged.
- WONDER derivative recovery holds do not consume repair packets; primary validation failures remain eligible.

## Source recovery regression checks

- The GitHub fixtures exercise transient GET failures, exhausted read retries, lost create/upload/publication responses, absent versus accepted mutations, and recovery of a matching incomplete starter asset. An uncertain DELETE is reconciled before another mutation; completed, digest-bearing or changed assets remain intact. Local processing receipts are reused.
- New FBI transport fixtures distinguish accepted robots HTTP 403 responses from real broker and object denials. Existing holds are migrated from saved safe receipts. An official signed-link refresh is bounded across restarts, preserves the failed attempt, and cannot bypass a shared broker denial. Completed private originals need no network permission check.
- New FBI encoding fixtures exercise byte 0xA0 in selected and unselected cells, UTF-8 read-ahead during header detection, valid UTF-8 preservation, reversible fallback provenance, undefined CP1252 bytes, and stable per-member counts across ordinary parsing passes. The actual California ZIP was not downloaded here; the user supplied the exact decode exception.
- The FCC receipts supplied by the user show two HTTP 200 IncompleteRead failures (512,753,664 and 12,582,912 bytes) followed by a 55-second URLError with zero response bytes. They do not show a size-cap failure. The updated retry policy counts all three saved attempts, permits two more, increases socket idle time, and persists transport cooldowns. A failed publisher response remains incomplete data.
- Release creation targets the verified remote `main` commit even while local checkpoints are queued. Existing drafts and assets are reused. Lost create responses and duplicate-asset responses reconcile once; other HTTP 422 errors are not blindly repeated. Error receipts preserve status, route, field, code and request ID while omitting raw payloads and credentials.
- The old Release transport discarded error bodies. Its 40 observed HTTP 422 failures therefore do not prove one cause for every request. The local-unpublished-target defect is confirmed in code and corrected; live recovery remains to be observed.
- FBI fixtures reproduce the user-supplied KY/, ND/ and NE-2018/ member layouts without a README. Tests retain every native observation through missing or ambiguous property/incident/agency/type/unit context, including literal zero, empty quantity, unknown units, duplicate native IDs and unparsed dates. Context is nullable and flagged, not guessed. Missing or ambiguous native drug tables remain explicit errors.
- The observed ACS 2017 TAR contains state ZIPs; 2018–2020 ZIPs store state ZIP members. Four 4-KiB publisher header reads confirmed those layouts; no whole archive was downloaded. Regression fixtures exercise all four editions, separate E/M matching, nested provenance and standalone readers. Directory-only access reads under 100 KB from a fixture containing over 2 MB of data.
- FCC tests exercise the existing collector with offline interrupted HTTP streams. They cover full-GET recovery without Range, preserved failed bytes/receipts, the durable five-attempt cap, completed-file reuse, permanent denial, cooldown expiration and disk reserve. A stale profile cannot be reused for a replacement response.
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
