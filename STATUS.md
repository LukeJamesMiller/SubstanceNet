# SubstanceNet status

## Current phase

Access test. No source list has been fixed. No collector, snapshot, or dataset class exists.

## Finished

Three of 61 candidate rows have access records.

- [Row 1: Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](access_test/row_01/record.md). Ready. Four file requests returned data.
- [Row 2: Census county population estimates](access_test/row_02/record.md). Ready by bulk file. The main workbook and the suggested extension for age, sex, and race returned data in separate tests. Neither file route needs a key.
- [Row 3: OMB metropolitan and micropolitan delineation files](access_test/row_03/record.md). Ready. One Census Bureau workbook and one Office of Management and Budget bulletin returned county memberships. Five delineations fall within the collection period. July 2015 is the preceding release.

[`access_test/progress.json`](access_test/progress.json) indexes investigated rows. [`access_test/SUMMARY.md`](access_test/SUMMARY.md) lists all 61 candidates. Rows 4 through 61 remain untested. Three other suggested extensions remain: rows 9, 36, and 46.

## In progress

Row 4. The Census Bureau file test returned 44,410 ZCTA–county pairs. HUD User returned no readable robots policy. Record the barrier and ask Luke for help before any HUD data request.

## Blocked work

[Q-001](QUESTIONS.md#q-001-open) is open. It concerns the separate Census Data API agreement for row 2 only. Do not register, accept the agreement, or send a key in a request address. The public files work without the API. No other access test waits on Q-001. Collection waits for Luke to fix the source list.

## Next work

Check `QUESTIONS.md` for rulings. Test row 4, HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files. Write one access record for both products. Verify each route separately; do not register for a HUD account.
