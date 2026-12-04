# SubstanceNet status

## Collection in progress

[Q-034](QUESTIONS.md#q-034-ruled) selected 52 sources. The [first snapshot](snapshots/first-2025-12/manifest.json) has files for 41. Eleven selected sources have no snapshot files yet: 9, 18, 26, 28, 29, 43, 46, 47, 50, 56 and 59. File presence is not proof of complete coverage. The phase checks have not passed. No class parameters or defaults have been designated.

- **Collected for the inventoried products:** rows 3, 6, 7, 12, 13, 49, 51–55. The [detailed collection record](docs/history/status-20261204.md#current-phase-and-decision) gives the source-specific periods, checks and caveats. Rows 32, 38 and 58 also have reconstructed tables for all inventoried releases; this does not establish all predecessor dates.
- **Partial:** Other sources with snapshot files still have coverage, product or parsing gaps. Each source directory has its own manifest. The [access inventory](access_test/SUMMARY.md) is not a collection checklist. Rows 15, 19, 20, 25, 30, 34, 35 and 60 remain Deferred outside the first collection. Row 31 is Out.

- **HUD Continuum of Care boundaries (row 5):** The historical HUD GIS layer yielded 3,118 features in eight vintage groups labeled 2016–2022. All attributes and polygons reconstructed. The two vintages labeled 2022 remain distinct. Three national boundary archives cover 2023–2025. These are native grantee areas, not county assignments. The first publication date of the 2016 predecessor candidate is unverified.

- **CDC opioid dispensing rates (row 14):** The 2017 and 2018 county tables and the 2019–2024 county map are parsed. The map supplies 18,864 county-years, including 356 unavailable rates. The last pre-2017 release remains unverified. No 2025 observations are in the supplied map. See the [county-map checks](snapshots/first-2025-12/row_14/county-map-issues.json).

- **CBP nationwide drug seizures (row 23):** All six listed CSVs and the December 2022 dictionary are in the snapshot. The earliest supplied observation is October 2018. Keep field offices and sectors separate from counties. See the [historical release checks](snapshots/first-2025-12/row_23/historical-issues.json).
- **Eviction Lab (row 45):** Both county products cover 2000–2018. The [proprietary counts](snapshots/first-2025-12/row_45/proprietary-issues.json) reconstruct 59,717 records separately from the estimates. The estimates codebook is in the snapshot; it does not define the proprietary rate denominator.

## Owner actions and next work

No question is open. The [eight December 4 handoff originals](manual/packages/collection-20261204/registration.json) for rows 14, 23 and 45 are registered and integrated. Six CBP and Eviction Lab download times were not supplied; do not infer them or request duplicate files. Q-035 canceled earlier MIT Election Lab versions. No version comparisons or repeat downloads for verification are due.

1. Use the [historical HUD boundary rosters](snapshots/first-2025-12/row_05/cart-boundary-rosters.json) to locate missing HUD Point-in-Time reports, next checking report addresses from both rosters labeled 2022. Do not normalize unusual identifiers or assume that a polygon proves a report exists.
2. Continue unblocked selected sources. Use GitHub Release assets for rows 18, 29, 47, 50 and 56 under their source-specific rulings. Do not infer historical observations from current registry entries. Verify new batches locally before moving on.

## Technical blockers and history

- **HUD Point-in-Time counts (row 44):** The 2025 roster has 386 reports for 388 areas. The [failures](snapshots/first-2025-12/row_44/local-report-failures.json) record HTTP 404 for AS-500 and MP-500 in each of 2023–2025 and AL-508 in 2024. HUD publication remains authorized. Seek publisher-linked alternatives. The 2025 GA-504 report prints January 22, 2024 as its count date; both labels are preserved. The [2025 regional table checks](snapshots/first-2025-12/row_44/regional-counts-2025-issues.json) cover 385 newly acquired reports; DC was parsed separately. For 2017, 394 of 396 roster areas have a report. AR-504 and MA-599 returned HTTP 404. Seek publisher-linked alternatives; no missing report is a zero. The [2017 count checks](snapshots/first-2025-12/row_44/regional-counts-2017-issues.json) cover 393 reports outside DC. For 2018, 392 of 393 roster areas have reports (MA-51X returned HTTP 404). For 2019, 392 of 394 have reports (AR-504 and MA-51X returned HTTP 404). Ten blank 2018 counts remain blank. Seek official alternatives without changing roster codes. Every roster area has a report for 2020 (384) and 2021 (385). In the 384 newly parsed 2021 reports outside DC, HUD excluded 33,375 count cells. The parser preserved their dashes and separately flagged 1,185 numeric counts in columns HUD cautions may be incomplete. The 2022 regional reports and the predecessor remain outstanding.
- CDC WONDER: the county forms returned HTTP 403 from the droplet. Q-005 authorizes use and Q-010 verifies three manual tests, not a full county-period export. A working collection route is still needed.
- CDC AtlasPlus: three county HIV POSTs timed out before headers. Q-015 still applies. Use changed endpoint access or a verified bulk route. Do not backfill from state results.
- HUD-USPS: Q-006 authorizes `HUD_API_TOKEN` via the Authorization header. Dated single-ZIP requests worked; national enumeration is unverified. The terms and documentation returned empty HTTP 202 replies. Use the dated route, not the 404 list path.
- See the [archived collection record](docs/history/status-20261204.md) for per-source failures, authorization and next technical steps. Older requests in that record do not supersede the [current rulings](QUESTIONS.md). [Historical run reports](results/archive/2026-12/) retain the checks as run.
- A prior run stopped on the HUD User token incident in `da57bab` while the CDC WONDER access test was unfinished. Luke authorized continuation. A separate unpublished CMS website credential was quarantined; the clean replacement `551086b` was published. [Redaction provenance](access_test/row_16/redactions.json) distinguishes original and sanitized bytes.

<!-- substancenet-supervisor-status:start -->
## Supervisor Status

- **State:** running
- **Run:** 20261204T135333Z-0ab42e79
- **Updated (UTC):** 2026-12-04T14:51:49.713694+00:00
- **Completed work units:** 9
- **Source progress:** 61/61 investigated; 52 Ready; 8 Deferred; 0 Needs Luke; 0 No route; 1 Out
- **Ordinary work published:** The normal checked publication for unit 9 includes this checkpoint. Earlier publication operations: 9.
- **Run report path:** results/20261204T135333Z-0ab42e79.md
- **Run API estimate:** $8.993781
- **Project API estimate:** $317.072521

**Reason**

Collected 767 HUD Point-in-Time reports. Including the previously collected District of Columbia reports, the snapshot now covers every area on the 2020 roster (384 of 384) and the 2021 roster (385 of 385). Local reconstruction verified 138,060 count cells in the new reports. For 2021, it preserved 33,375 printed dashes as source exclusions—not zeros—and flagged 1,185 numeric counts as potentially incomplete. No new request failed. The row 44 manifest and sidecar checks passed for 6,239 files.

Configured run cap $100.0; cumulative project cap $450.0; remaining estimated allowance $91.006219.

**Next action**

Use both HUD boundary rosters labeled 2022 to locate that year's reports. Preserve the distinct boundary vintages, request each report address once, and validate the published identifiers, dates, and counts.

<!-- substancenet-supervisor-status:end -->
