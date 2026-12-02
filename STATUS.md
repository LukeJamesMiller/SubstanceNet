# SubstanceNet status

## Current phase

Access test. No source list has been fixed. No collector, snapshot, or dataset class exists.

## Finished

Eight of 61 candidate rows have access records.

- [Row 1: Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](access_test/row_01/record.md). Ready. Four file requests returned data.
- [Row 2: Census county population estimates](access_test/row_02/record.md). Ready by bulk file. The main workbook and the suggested extension for age, sex, and race returned data in separate tests. Neither file route needs a key.
- [Row 3: OMB metropolitan and micropolitan delineation files](access_test/row_03/record.md). Ready. One Census Bureau workbook and one Office of Management and Budget bulletin returned county memberships. Five delineations fall within the collection period. July 2015 is the preceding release.
- [Row 4: HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](access_test/row_04/record.md). Needs Luke for the HUD product. The Census Bureau product is Ready. Two national releases are posted. The 2010 test file has 44,410 ZCTA–county pairs.
- [Row 5: HUD Continuum of Care boundary files](access_test/row_05/record.md). Ready on HUD’s GIS server. Verified two polygon layers. The historical layer has 2016 as the preceding vintage and two vintage dates for records labeled 2022. FY 2024 is documented separately.
- [Row 6: Census Gazetteer county file](access_test/row_06/record.md). Ready. One 195-byte text file returned the District of Columbia identifiers, areas and internal point. Ten national archives cover all nine annual vintages plus 2016.
- [Row 7: NCHS Urban-Rural Classification Scheme for Counties](access_test/row_07/record.md). Needs Luke. The CDC catalog confirms the six 2013 class names and their use in overdose reporting, but no county assignment file route passed.
- [Row 8: HIDTA county designations](access_test/row_08/record.md). Ready. Federal publications name designated areas. Nine in-period Federal Register notices and a separate September 2025 release document changes. Notice publication dates are not necessarily county effective dates.

[`access_test/progress.json`](access_test/progress.json) indexes investigated rows. [`access_test/SUMMARY.md`](access_test/SUMMARY.md) lists all 61 candidates. Rows 9 through 61 remain untested. Three other suggested extensions remain: rows 9, 36, and 46.

## In progress

Row 9: CDC WONDER multiple cause of death, including the suggested extension.

## Blocked work

[Q-004](QUESTIONS.md#q-004-open) blocks row 7. The public CDC classification pages and their reuse notices need a browser check. No credential or data download is requested.

[Q-003](QUESTIONS.md#q-003-open) asks whether Luke will request public HUD file links for row 5’s later editions. It does not block the working HUD GIS routes. No ArcGIS Online data export is authorized.

[Q-002](QUESTIONS.md#q-002-open) blocks the HUD product in row 4. HUD User returned no readable robots policy. No other route to the quarterly ZIP-to-county address ratios passed. No credentials or data files are requested from Luke now.

[Q-001](QUESTIONS.md#q-001-ruled) declines the separate Census Data API agreement for row 2. No Census API key is needed. Ask again only if a collection-period vintage exists only through the API. Collection waits for Luke to fix the source list.

## Next work

Check `QUESTIONS.md` for rulings. Test row 9, CDC WONDER multiple cause of death. Check its data-use restrictions before any data request. Test alcohol-induced deaths and suicides separately from the main overdose product. Collection still waits for a fixed source list.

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
