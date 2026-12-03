# SubstanceNet status

## Current phase

Access test. No source list has been fixed. No collector, snapshot, or dataset class exists.

## Finished

Ten of 61 candidate rows have access records.

- [Row 1: Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](access_test/row_01/record.md). Ready. Four file requests returned data.
- [Row 2: Census county population estimates](access_test/row_02/record.md). Ready by bulk file. The main workbook and the suggested extension for age, sex, and race returned data in separate tests. Neither file route needs a key.
- [Row 3: OMB metropolitan and micropolitan delineation files](access_test/row_03/record.md). Ready. One Census Bureau workbook and one Office of Management and Budget bulletin returned county memberships. Five delineations fall within the collection period. July 2015 is the preceding release.
- [Row 4: HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](access_test/row_04/record.md). Earlier test stopped before the API call. Q-006 now authorizes the test without browser copies. The token was supplied but not sent. The Census Bureau product is Ready. Two national releases are posted. The 2010 test file has 44,410 ZCTA–county pairs.
- [Row 5: HUD Continuum of Care boundary files](access_test/row_05/record.md). Ready on HUD’s GIS server. Verified two polygon layers. The historical layer has 2016 as the preceding vintage and two vintage dates for records labeled 2022. Three national ZIP addresses labeled 2023, 2024 and 2025 returned HTTP 200 headers. Luke has now approved those three archives under Q-007.
- [Row 6: Census Gazetteer county file](access_test/row_06/record.md). Ready. One 195-byte text file returned the District of Columbia identifiers, areas and internal point. Ten national archives cover all nine annual vintages plus 2016.
- [Row 7: NCHS Urban-Rural Classification Scheme for Counties](access_test/row_07/record.md). The 2023 CSV and 2013 workbook both returned HTTP 200 headers. Their documentation was refused. Q-008 now authorizes both file tests. Neither file has yet been downloaded.
- [Row 8: HIDTA county designations](access_test/row_08/record.md). Ready. Federal publications name designated areas. Nine in-period Federal Register notices and a separate September 2025 release document changes. Notice publication dates are not necessarily county effective dates.
- [Row 9: CDC WONDER multiple cause of death](access_test/row_09/record.md). Authorized under Q-005. Needs Luke only for a browser test under Q-010. All three form entry pages returned HTTP 403. No form agreement could be accepted, and no county query or export was made for overdose deaths by drug type, alcohol-induced deaths or suicides.
- [Row 10: CDC provisional county overdose counts](access_test/row_10/record.md). Needs Luke under Q-009. Current ending months start in January 2020, not January 2015. The 2015 date is verified as historical catalog metadata. The CSV header request succeeded. No county counts were fetched.

[`access_test/progress.json`](access_test/progress.json) indexes investigated rows. [`access_test/SUMMARY.md`](access_test/SUMMARY.md) lists all 61 candidates. Rows 11 through 61 remain untested. Two suggested extensions remain uninvestigated: rows 36 and 46.

## Recovery

The previous run stopped on the HUD User API token exposure in `da57bab`. The CDC WONDER access test was unfinished when it stopped. Luke's override at `e777b95` authorizes continuation without rewriting history or requiring replacement. Merged both branches. Use the environment variable `HUD_API_TOKEN` for the authorized HUD User API test. Do not record its value.

## In progress

Q-001 through Q-005 have been acted on. Three rulings arrived while publishing unit 6. The operator must still implement them. The prior access records for rows 4, 5 and 7 predate those approvals; no further decision or documentation copy is needed for them.

- [Q-006](QUESTIONS.md#q-006-open): test the HUD-USPS ZIP Code Crosswalk API for one ZIP Code and quarter and check quarterly coverage. Use the supplied environment credential in the Authorization header.
- [Q-007](QUESTIONS.md#q-007-open): record approval for the three national boundary archives and the existing headers. Each exceeds 10 MB. Do not download the archives in the access test.
- [Q-008](QUESTIONS.md#q-008-open): test and validate the two approved county classification files. Record coverage and the available citation and release information.

## Blocked work

[Q-009](QUESTIONS.md#q-009-open) blocks the row 10 data test. CDC declares the county table public domain. Its linked terms state a non-endorsement condition. No credential or browser download is requested.

[Q-010](QUESTIONS.md#q-010-open) asks for manual browser tests of the CDC WONDER county exports. The post-authorization requests all returned HTTP 403, including the index, agreement, and three form entry pages. The [Q-005 authorization](QUESTIONS.md#q-005-ruled) stands. No credential is requested.

[Q-001](QUESTIONS.md#q-001-ruled) declines the separate Census Data API agreement for row 2. No Census API key is needed. Ask again only if a collection-period vintage exists only through the API. Collection waits for Luke to fix the source list.

## Next work

Apply Q-006, Q-007 and Q-008 in separate units before testing row 11, NCHS model-based county overdose rates. Luke’s override at `46f9309` treats unavailable documentation on these sources and CDC WONDER as a documentation gap, not a reason to request permission. Collection waits for the fixed-source-list ruling.

<!-- substancenet-supervisor-status:start -->
## Supervisor Status

- **State:** running
- **Run:** 20261202T235009Z-607a44a9
- **Updated (UTC):** 2026-12-02T23:50:10.208128+00:00
- **Completed work units:** 0
- **Ordinary work published:** No publication has been attempted in this run yet.
- **Run report path:** results/20261202T235009Z-607a44a9.md
- **Run API estimate:** $0.000000
- **Project API estimate:** $27.262762

**Reason**

The manually initiated supervisor run is active.

**Next action**

See the project progress below and the current run report.

<!-- substancenet-supervisor-status:end -->
