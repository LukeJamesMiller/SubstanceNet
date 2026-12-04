# SubstanceNet status

## Collection in progress

[Q-034](QUESTIONS.md#q-034-ruled) selected 52 sources. The [first snapshot](snapshots/first-2025-12/manifest.json) has files for 41. Eleven selected sources have no snapshot files yet: 9, 18, 26, 28, 29, 43, 46, 47, 50, 56 and 59. File presence is not proof of complete coverage. The phase checks have not passed. No class parameters or defaults have been designated.

- **Collected for the inventoried products:** rows 3, 6, 7, 12, 13, 49, 51–55. The [detailed collection record](docs/history/status-20261204.md#current-phase-and-decision) gives the source-specific periods, checks and caveats. Rows 32, 38 and 58 also have reconstructed tables for all inventoried releases; this does not establish all predecessor dates.
- **Partial:** Other sources with snapshot files still have coverage, product or parsing gaps. Each source directory has its own manifest. The [access inventory](access_test/SUMMARY.md) is not a collection checklist. Rows 15, 19, 20, 25, 30, 34, 35 and 60 remain Deferred outside the first collection. Row 31 is Out.

- **CDC opioid dispensing rates (row 14):** The 2017 and 2018 county tables and the 2019–2024 county map are parsed. The map supplies 18,864 county-years, including 356 unavailable rates. The last pre-2017 release remains unverified. No 2025 observations are in the supplied map. See the [county-map checks](snapshots/first-2025-12/row_14/county-map-issues.json).

## Owner actions and next work

No question is open. The [eight December 4 handoff originals](manual/packages/collection-20261204/registration.json) for rows 14, 23 and 45 are registered. The two CDC files are integrated; six CBP and Eviction Lab files await integration. Six CBP and Eviction Lab download times were not supplied; do not infer them or request duplicate files. Q-035 canceled earlier MIT Election Lab versions. No version comparisons or repeat downloads for verification are due.

1. Add the two historical CBP releases and dictionary under Q-014. Integrate the separate Eviction Lab proprietary counts and documentation under Q-036.
2. Continue the 2025 HUD Point-in-Time count roster. In 2024, 384 of 387 areas have reports. The AL-508, AS-500 and MP-500 attachment paths returned HTTP 404. Two 2023 reports also remain missing. Seek publisher-linked alternatives, not retries of unchanged addresses. Earlier rosters and the predecessor are outstanding.
3. Continue unblocked selected sources. Use GitHub Release assets for rows 18, 29, 47, 50 and 56 under their source-specific rulings. Do not infer historical observations from current registry entries. Verify new batches locally before moving on.

## Technical blockers and history

- CDC WONDER: the county forms returned HTTP 403 from the droplet. Q-005 authorizes use and Q-010 verifies three manual tests, not a full county-period export. A working collection route is still needed.
- CDC AtlasPlus: three county HIV POSTs timed out before headers. Q-015 still applies. Use changed endpoint access or a verified bulk route. Do not backfill from state results.
- HUD-USPS: Q-006 authorizes `HUD_API_TOKEN` via the Authorization header. Dated single-ZIP requests worked; national enumeration is unverified. The terms and documentation returned empty HTTP 202 replies. Use the dated route, not the 404 list path.
- See the [archived collection record](docs/history/status-20261204.md) for per-source failures, authorization and next technical steps. Older requests in that record do not supersede the [current rulings](QUESTIONS.md). [Historical run reports](results/archive/2026-12/) retain the checks as run.
- A prior run stopped on the HUD User token incident in `da57bab` while the CDC WONDER access test was unfinished. Luke authorized continuation. A separate unpublished CMS website credential was quarantined; the clean replacement `551086b` was published. [Redaction provenance](access_test/row_16/redactions.json) distinguishes original and sanitized bytes.

<!-- substancenet-supervisor-status:start -->
## Supervisor Status

- **State:** running
- **Run:** 20261204T135333Z-0ab42e79
- **Updated (UTC):** 2026-12-04T14:00:49.793739+00:00
- **Completed work units:** 2
- **Source progress:** 61/61 investigated; 52 Ready; 8 Deferred; 0 Needs Luke; 0 No route; 1 Out
- **Ordinary work published:** The normal checked publication for unit 2 includes this checkpoint. Earlier publication operations: 2.
- **Run report path:** results/20261204T135333Z-0ab42e79.md
- **Run API estimate:** $3.967376
- **Project API estimate:** $312.046116

**Reason**

Completed and published repository-organization-001. All 11 relocated handoff files matched their prior Git blobs, all 61 access records resolved, and all 37 owner rulings were preserved verbatim. The affected snapshot manifests passed local hash checks. No observations were redownloaded or reparsed. The first snapshot contains files for 41 of 52 selected sources; collection is not complete.

Configured run cap $100.0; cumulative project cap $450.0; remaining estimated allowance $96.032624.

**Next action**

Integrate the registered CDC county dispensing JSON for 2019–2024 under Q-037, verify its derived table against the original, then process the CBP and Eviction Lab handoffs. No owner action is needed.

<!-- substancenet-supervisor-status:end -->
