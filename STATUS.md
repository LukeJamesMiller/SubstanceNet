# SubstanceNet status

## Current phase

Access test. No source list has been fixed. No collector, snapshot, or dataset class exists.

## Finished

Four of 61 candidate rows have access records.

- [Row 1: Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](access_test/row_01/record.md). Ready. Four file requests returned data.
- [Row 2: Census county population estimates](access_test/row_02/record.md). Ready by bulk file. The main workbook and the suggested extension for age, sex, and race returned data in separate tests. Neither file route needs a key.
- [Row 3: OMB metropolitan and micropolitan delineation files](access_test/row_03/record.md). Ready. One Census Bureau workbook and one Office of Management and Budget bulletin returned county memberships. Five delineations fall within the collection period. July 2015 is the preceding release.
- [Row 4: HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](access_test/row_04/record.md). Needs Luke for the HUD product. The Census Bureau product is Ready. Two national releases are posted. The 2010 test file has 44,410 ZCTA–county pairs.

[`access_test/progress.json`](access_test/progress.json) indexes investigated rows. [`access_test/SUMMARY.md`](access_test/SUMMARY.md) lists all 61 candidates. Rows 5 through 61 remain untested. Three other suggested extensions remain: rows 9, 36, and 46.

## In progress

Testing row 5, HUD Continuum of Care boundary files. Two HUD GIS layers returned District of Columbia polygons. Later releases lack a passing route. The access record and question are in preparation.

## Blocked work

[Q-002](QUESTIONS.md#q-002-open) blocks the HUD product in row 4. HUD User returned no readable robots policy. No other route to the quarterly ZIP-to-county address ratios passed. No credentials or data files are requested from Luke now.

[Q-001](QUESTIONS.md#q-001-ruled) declines the separate Census Data API agreement for row 2. No Census API key is needed. Ask again only if a collection-period vintage exists only through the API. Collection waits for Luke to fix the source list.

## Next work

Check `QUESTIONS.md` for rulings. Test row 5, HUD Continuum of Care boundary files. Check its own file routes, terms and robots policies. Do not assume the HUD User crosswalk barrier also blocks those files.
