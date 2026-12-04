# SubstanceNet status

## Collection in progress

[Q-034](QUESTIONS.md#q-034-ruled) selected 52 sources. The [first snapshot](snapshots/first-2025-12/manifest.json) has files for 41. Eleven selected sources have no snapshot files yet: 9, 18, 26, 28, 29, 43, 46, 47, 50, 56 and 59. File presence is not proof of complete coverage. The phase checks have not passed. No class parameters or defaults have been designated.

- **Collected for the inventoried products:** rows 3, 6, 7, 12, 13, 49, 51–55. The [detailed collection record](docs/history/status-20261204.md#current-phase-and-decision) gives the source-specific periods, checks and caveats. Rows 32, 38 and 58 also have reconstructed tables for all inventoried releases; this does not establish all predecessor dates.
- **Partial:** Other sources with snapshot files still have coverage, product or parsing gaps. Each source directory has its own manifest. The [access inventory](access_test/SUMMARY.md) is not a collection checklist. Rows 15, 19, 20, 25, 30, 34, 35 and 60 remain Deferred outside the first collection. Row 31 is Out.

## Owner actions and next work

No question is open. The [eight December 4 handoff originals](manual/packages/collection-20261204/registration.json) for rows 14, 23 and 45 are registered, not yet integrated. Six CBP and Eviction Lab download times were not supplied; do not infer them or request duplicate files. Q-035 canceled earlier MIT Election Lab versions. No version comparisons or repeat downloads for verification are due.

1. Integrate and parse the CDC county dispensing JSON for 2019–2024 under Q-037. Add the two historical CBP releases and dictionary under Q-014. Integrate the separate Eviction Lab proprietary counts and documentation under Q-036.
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
- **Updated (UTC):** 2026-12-04T13:57:06.135314+00:00
- **Completed work units:** 1
- **Source progress:** 61/61 investigated; 52 Ready; 8 Deferred; 0 Needs Luke; 0 No route; 1 Out
- **Ordinary work published:** The normal checked publication for unit 1 includes this checkpoint. Earlier publication operations: 0.
- **Run report path:** results/20261204T135333Z-0ab42e79.md
- **Run API estimate:** $1.794129
- **Project API estimate:** $309.872869

**Reason**

Recovered 383 HUD Point-in-Time reports for 2024 and verified all 88,856 published count cells against the saved PDFs. Three roster entries still lack reports after HTTP 404 responses. Merged the owner’s rulings without rewriting history. Registered eight CDC, CBP and Eviction Lab handoff files totaling 10,788,614 bytes. The six individually uploaded files lack publisher download times; none were inferred. Registration is complete, but snapshot integration is not.

Configured run cap $100.0; cumulative project cap $450.0; remaining estimated allowance $98.205871.

**Next action**

Finish repository-organization-001, check affected paths and supervisor entry points, then integrate and parse the registered handoffs. Continue the 2025 HUD report roster without retrying unchanged failed addresses.

<!-- substancenet-supervisor-status:end -->
