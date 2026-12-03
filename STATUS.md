# SubstanceNet status

## Current phase

Access test. No source list has been fixed. No collector, snapshot, or dataset class exists.

## Finished

Nine of 61 candidate rows have access records.

- [Row 1: Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](access_test/row_01/record.md). Ready. Four file requests returned data.
- [Row 2: Census county population estimates](access_test/row_02/record.md). Ready by bulk file. The main workbook and the suggested extension for age, sex, and race returned data in separate tests. Neither file route needs a key.
- [Row 3: OMB metropolitan and micropolitan delineation files](access_test/row_03/record.md). Ready. One Census Bureau workbook and one Office of Management and Budget bulletin returned county memberships. Five delineations fall within the collection period. July 2015 is the preceding release.
- [Row 4: HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](access_test/row_04/record.md). Needs Luke for the two public HUD User API pages under Q-006. The token was supplied but not sent. The Census Bureau product is Ready. Two national releases are posted. The 2010 test file has 44,410 ZCTA–county pairs.
- [Row 5: HUD Continuum of Care boundary files](access_test/row_05/record.md). Ready on HUD’s GIS server. Verified two polygon layers. The historical layer has 2016 as the preceding vintage and two vintage dates for records labeled 2022. Three national ZIP addresses labeled 2023, 2024 and 2025 returned HTTP 200 headers. Q-007 concerns the terms for these three files only.
- [Row 6: Census Gazetteer county file](access_test/row_06/record.md). Ready. One 195-byte text file returned the District of Columbia identifiers, areas and internal point. Ten national archives cover all nine annual vintages plus 2016.
- [Row 7: NCHS Urban-Rural Classification Scheme for Counties](access_test/row_07/record.md). Needs Luke. The 2023 CSV and 2013 workbook both returned HTTP 200 headers. Their reuse terms remain unverified. No classification file was downloaded.
- [Row 8: HIDTA county designations](access_test/row_08/record.md). Ready. Federal publications name designated areas. Nine in-period Federal Register notices and a separate September 2025 release document changes. Notice publication dates are not necessarily county effective dates.
- [Row 9: CDC WONDER multiple cause of death](access_test/row_09/record.md). Needs Luke. The current agreement and route documentation returned HTTP 403. The three catalog license declarations do not establish the terms of current county exports. No data request was made for overdose by drug type, alcohol-induced deaths or suicides.

[`access_test/progress.json`](access_test/progress.json) indexes investigated rows. [`access_test/SUMMARY.md`](access_test/SUMMARY.md) lists all 61 candidates. Rows 10 through 61 remain untested. Two suggested extensions remain uninvestigated: rows 36 and 46.

## Recovery

The previous run stopped on the HUD User API token exposure in `da57bab`. The CDC WONDER access test was unfinished when it stopped. Luke's override at `e777b95` authorizes continuation without rewriting history or requiring replacement. Merged both branches. Use the environment variable `HUD_API_TOKEN` for the authorized HUD User API test. Do not record its value.

## In progress

Row 10 documentation and file-header checks finished. The license declaration, linked use condition and conflicting historical start dates have been identified. The question checkpoint and access record remain. All four answered questions have been acted on.

## Blocked work

[Q-008](QUESTIONS.md#q-008-open) blocks the row 7 NCHS Urban-Rural Classification Scheme for Counties data test. The files advertise 341,380 bytes combined. The classification and reuse pages returned HTTP 403. Luke can supply those public pages without downloading either file.

[Q-007](QUESTIONS.md#q-007-open) requests the public reuse notices for the 2023, 2024 and 2025 HUD Continuum of Care national boundary archives. The file headers account for 94,033,106 bytes. The file index and policy page returned 404 on the droplet. No ZIP download is needed in this phase. Row 5 remains Ready on the HUD GIS server.

[Q-006](QUESTIONS.md#q-006-open) blocks the HUD product in row 4. All four HUD User GETs returned HTTP 202 with no body. Luke needs to save the public API Terms of Service and crosswalk API guide by hand. No new credential or manual data download is needed. The Census Bureau product remains Ready.

[Q-005](QUESTIONS.md#q-005-open) blocks the CDC WONDER mortality data tests for row 9. Luke needs to retrieve the public policy and route instructions before the current terms can be assessed. No agreement or export is authorized.

[Q-001](QUESTIONS.md#q-001-ruled) declines the separate Census Data API agreement for row 2. No Census API key is needed. Ask again only if a collection-period vintage exists only through the API. Collection waits for Luke to fix the source list.

## Next work

Check `QUESTIONS.md` for new rulings. Otherwise test row 10, CDC provisional county overdose counts, including its start date and its monthly 12-month-ending periods. Use the robots and User-Agent rules in Q-002. Collection waits for the fixed-source-list ruling.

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
