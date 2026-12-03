# SubstanceNet status

## Current phase

Access test. No source list has been fixed. No collector, snapshot, or dataset class exists.

## Finished

Ten of 61 candidate rows have access records.

- [Row 1: Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](access_test/row_01/record.md). Ready. Four file requests returned data.
- [Row 2: Census county population estimates](access_test/row_02/record.md). Ready by bulk file. The main workbook and the suggested extension for age, sex, and race returned data in separate tests. Neither file route needs a key.
- [Row 3: OMB metropolitan and micropolitan delineation files](access_test/row_03/record.md). Ready. One Census Bureau workbook and one Office of Management and Budget bulletin returned county memberships. Five delineations fall within the collection period. July 2015 is the preceding release.
- [Row 4: HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](access_test/row_04/record.md). Ready for both products. The authorized HUD API returned one ZIP Code in all 36 quarters of 2017–2025 and in 2016 Q4. The 2010 Census Bureau file has 44,410 ZCTA–county pairs. The 2020 file returned HTTP 200 headers.
- [Row 5: HUD Continuum of Care boundary files](access_test/row_05/record.md). Ready on HUD’s GIS server. Verified two polygon layers. The historical layer has 2016 as the preceding vintage and two vintage dates for records labeled 2022. Three national ZIP addresses labeled 2023, 2024 and 2025 returned HTTP 200 headers. Q-007 authorizes access, use and public redistribution of those three archives. The header-only tests are complete. No help from Luke is needed.
- [Row 6: Census Gazetteer county file](access_test/row_06/record.md). Ready. One 195-byte text file returned the District of Columbia identifiers, areas and internal point. Ten national archives cover all nine annual vintages plus 2016.
- [Row 7: NCHS Urban-Rural Classification Scheme for Counties](access_test/row_07/record.md). Ready. Q-008 authorizes both original files. The 2013 workbook has 3,149 distinct county identifiers. The 2023 CSV has 3,156 distinct state-and-county pairs. It includes eight Connecticut counties alongside nine planning regions. No intervening year was assigned.
- [Row 8: HIDTA county designations](access_test/row_08/record.md). Ready. Federal publications name designated areas. Nine in-period Federal Register notices and a separate September 2025 release document changes. Notice publication dates are not necessarily county effective dates.
- [Row 9: CDC WONDER multiple cause of death](access_test/row_09/record.md). Authorized under Q-005. Q-010 approves external browser exports as test evidence; their validation is pending. Luke need not perform another browser test. All three form entry pages returned HTTP 403. On the droplet no form agreement could be accepted, and no county query or export was made for overdose deaths by drug type, alcohol-induced deaths or suicides.
- [Row 10: CDC provisional county overdose counts](access_test/row_10/record.md). Ready. Under Q-009, the public API returned Wrangell, Alaska, for the 12 months ending December 31, 2025. A separate inventory verified 75 consecutive ending months. Of these, 72 are in scope, from January 2020 through December 2025. January 2015 is historical catalog metadata, not verified county observations.

[`access_test/progress.json`](access_test/progress.json) indexes investigated rows. [`access_test/SUMMARY.md`](access_test/SUMMARY.md) lists all 61 candidates. Rows 11 through 61 remain untested. Two suggested extensions remain uninvestigated: rows 36 and 46.

## Recovery

The previous run stopped on the HUD User API token exposure in `da57bab`. The CDC WONDER access test was unfinished when it stopped. Luke's override at `e777b95` authorizes continuation without rewriting history or requiring replacement. Merged both branches. Use the environment variable `HUD_API_TOKEN` for the authorized HUD User API test. Do not record its value.

## Access problems and next technical steps

- **HUD-USPS ZIP Code Crosswalk:** the terms, API guide and file selector returned empty HTTP 202 replies. Under Q-006 these are documentation gaps. The attempted release-list path `/hudapi/public/usps/list` returned a 60-byte JSON 404. The federal catalog search returned three unrelated titles. The [dated ZIP-to-county queries](access_test/row_04/record.md#hud-api-and-quarterly-coverage) worked for every requested quarter. Use the dated API, not the list path. If the source is selected, verify national enumeration and size during collection. The one-ZIP test does not establish either. No new permission or manual copy is needed.
- **HUD Continuum of Care boundary files:** GET requests to the [HUD Exchange GIS Tools index and policy page](access_test/row_05/record.md#later-national-archives) returned HTTP 404. Both robots addresses also returned HTTP 404 (no robots rule under Q-002). These replies do not establish file-specific notices. Two layer-level metadata URLs returned HTTP 404; the service-level metadata was readable. The [request log](access_test/row_05/requests/discovery.json) gives the other unsuccessful documentation leads. The unavailable pages do not block Q-007. All three national archive HEAD requests succeeded. They total 94,033,106 advertised bytes. No archive body was requested. If selected, download and hash the whole files during collection and check their dates, geography and notices. No manual page copy is needed. The separate Esri-hosted route remains unused; Q-007 does not change its terms.
- **NCHS Urban-Rural Classification Scheme for Counties:** the [CDC classification page and reuse policy](access_test/row_07/record.md#file-and-page-checks-under-q-004) returned HTTP 403. The [2013 methodology PDF request](access_test/row_07/requests/methodology-2013.json) also returned HTTP 403. The [route search](access_test/row_07/record.md#route-search) found outcome metadata, not a release inventory. These are documentation gaps. Q-008 authorizes download, use and public redistribution of both files. Both GETs passed validation. Exact release dates, file-specific citation wording and changes in classification criteria remain unverified. If selected, recheck the official documentation when accessible. Cite NCHS and the edition-specific file in the meantime. No manual action is needed.
- **CDC WONDER multiple cause of death:** the droplet's three form entry pages returned HTTP 403. Q-005 authorizes the tests. Q-010 approves external browser evidence for validation. Do not infer unattended access or complete period coverage from the ruling. Recheck the evidence handoff below.
- **CDC provisional county overdose counts:** the [NCHS visualization, reuse page and policies page](access_test/row_10/record.md#request-log) returned HTTP 403. The CDC website robots reply was 403; the API documentation robots reply was 404. These are not prohibitions on the data portal API. Its public-domain license is readable, and Q-009 authorizes analysis and publication without implied endorsement. Both API tests returned HTTP 200. The CSV HEAD returned no usable size. No numerical archive for 2017–2019 ending months was verified. If selected, use the public data portal, measure the downloaded bytes and check county-period coverage and all source flags during collection. Do not treat earlier catalog dates as observations.

Luke’s operator controls at `0644590` approve ordinary attribution, source citation and non-endorsement conditions. Record and observe those conditions. They do not, on their own, require another permission request.

## In progress

Q-001 through Q-009 have been acted on. Q-010 awaits implementation. No new permission is needed.

- [Q-010](QUESTIONS.md#q-010-open): validate and register the three original external browser exports and their provenance. Luke names `access_test/row_09/q010_browser_20261203/`. The three TSV exports and provenance arrived in `0828079`. The eight files listed in the upload manifest match its hashes, including the committed bytes. The export contents, provenance and remaining coverage limitations still need the row 9 review. Do not request another export or treat the ruling as hash verification. The droplet form refusals and the coverage check remain separate from the browser evidence.

## Blocked work

[Q-001](QUESTIONS.md#q-001-ruled) declines the separate Census Data API agreement for row 2. No Census API key is needed. Ask again only if a collection-period vintage exists only through the API. Collection waits for Luke to fix the source list.

## Next work

Validate the three external CDC WONDER exports under Q-010 next. Row 11, NCHS model-based county overdose rates, remains the first untested candidate. Luke’s override at `0644590` treats unavailable documentation on the approved routes as a documentation gap, not a reason to request permission. Collection waits for the fixed-source-list ruling.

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
