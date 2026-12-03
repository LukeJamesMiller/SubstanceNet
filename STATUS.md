# SubstanceNet status

## Publication recovery

GitHub rejected unpublished commit `7a82898` because four CMS.gov documentation responses carried a Mapbox credential. Under the recovery instructions at `71b28e7`, the original local history, working tree and worker artifacts were backed up outside the repository with account-only access. The replacement starts at the published status and owner history. Four explicitly labeled sanitized copies replace the original website responses. The [manifest](access_test/row_16/redactions.json) distinguishes the original and public hashes and sizes. No scientific data were redacted. Clean replacement `551086b` passed ordinary publication. The rejected commit is not its ancestor.

## Current phase

Access test. No source list has been fixed. No collector, snapshot, or dataset class exists.

## Finished

17 of 61 candidate rows have been investigated: 16 Ready, one Deferred and none awaiting Luke.

- [Row 1: Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](access_test/row_01/record.md). Ready. Four file requests returned data.
- [Row 2: Census county population estimates](access_test/row_02/record.md). Ready by bulk file. The main workbook and the suggested extension for age, sex, and race returned data in separate tests. Neither file route needs a key.
- [Row 3: OMB metropolitan and micropolitan delineation files](access_test/row_03/record.md). Ready. One Census Bureau workbook and one Office of Management and Budget bulletin returned county memberships. Five delineations fall within the collection period. July 2015 is the preceding release.
- [Row 4: HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](access_test/row_04/record.md). Ready for both products. The authorized HUD API returned one ZIP Code in all 36 quarters of 2017–2025 and in 2016 Q4. The 2010 Census Bureau file has 44,410 ZCTA–county pairs. The 2020 file returned HTTP 200 headers.
- [Row 5: HUD Continuum of Care boundary files](access_test/row_05/record.md). Ready on HUD’s GIS server. Verified two polygon layers. The historical layer has 2016 as the preceding vintage and two vintage dates for records labeled 2022. Three national ZIP addresses labeled 2023, 2024 and 2025 returned HTTP 200 headers. Q-007 authorizes access, use and public redistribution of those three archives. The header-only tests are complete. No help from Luke is needed.
- [Row 6: Census Gazetteer county file](access_test/row_06/record.md). Ready. One 195-byte text file returned the District of Columbia identifiers, areas and internal point. Ten national archives cover all nine annual vintages plus 2016.
- [Row 7: NCHS Urban-Rural Classification Scheme for Counties](access_test/row_07/record.md). Ready. Q-008 authorizes both original files. The 2013 workbook has 3,149 distinct county identifiers. The 2023 CSV has 3,156 distinct state-and-county pairs. It includes eight Connecticut counties alongside nine planning regions. No intervening year was assigned.
- [Row 8: HIDTA county designations](access_test/row_08/record.md). Ready. Federal publications name designated areas. Nine in-period Federal Register notices and a separate September 2025 release document changes. Notice publication dates are not necessarily county effective dates.
- [Row 9: CDC WONDER multiple cause of death](access_test/row_09/record.md). Ready on the external browser route under Q-005 and Q-010. Verified three original TSV exports for Los Angeles County (`06037`), 2019: heroin-involved overdose, alcohol-induced deaths and suicides. The final 2018–2024 single-race database returned one unsuppressed observation per query. The files retain the two total rows per export, citations, query settings and caveats.
- [Row 10: CDC provisional county overdose counts](access_test/row_10/record.md). Ready. Under Q-009, the public API returned Wrangell, Alaska, for the 12 months ending December 31, 2025. A separate inventory verified 75 consecutive ending months. Of these, 72 are in scope, from January 2020 through December 2025. January 2015 is historical catalog metadata, not verified county observations.
- [Row 11: NCHS model-based county overdose rates](access_test/row_11/record.md). Ready. The public county API returned a numerical rate and both limits for Autauga County, Alabama, in 2021. The current table has 19 annual periods from 2003 through 2021. Five years overlap the collection period. The two historical tables publish ranges, not point estimates.
- [Row 12: CDC provisional overdose counts by drug class](access_test/row_12/record.md). Ready for the state and regional APIs. Both returned reported counts. California also returned a predicted opioid count and `Percent with drugs specified` for December 2025. The state table has all 108 ending months in scope. The regional table has 84, starting in January 2019. Both use 12-month windows. Only the state table is released monthly. The regional metadata list a six-month release interval.
- [Row 13: NCHS provisional COVID-19 deaths by county](access_test/row_13/record.md). Ready. The NCHS county-week API returned 1,998 deaths involving COVID-19 in Los Angeles County for the week ending January 9, 2021. The inventory has 3,142 county codes at each of 170 week ends, January 4, 2020 through April 1, 2023. Of 534,140 records, 145,641 lack a numerical COVID-19 count. Zero is a separate published value.
- [Row 14: CDC opioid dispensing rates](access_test/row_14/research_20261203T022819Z-35c5d659_76f17483a0d7/record.md). Ready under Q-011. The official 2018 archive returned 2,881 county rows in 50 states and the District of Columbia. The current CDC table GET returned HTTP 403. Check current access on a changed route, verify the method change and resolve conflicting labels before using the archived 2019 table.

- [Row 15: CDC buprenorphine and naloxone dispensing rates](access_test/row_15/research_20261203T022819Z-35c5d659_adcdb67934bb/record.md). Deferred under Q-012. Separate authorized buprenorphine and naloxone map GETs returned HTML denials (HTTP 403, 479 and 483 bytes). No separate browser documentation was located in the checkout. Inspect new browser provenance for an official export before another attempt. Do not substitute national observations.

- [Row 16: CMS Medicare Part D opioid prescribing rates by geography](access_test/row_16/record.md). Ready. The dated API returned one overall rate for Autauga County in 2024. It returned 12 annual labels for that county (2013–2024), eight in scope. The public CSV covers multiple data years and is 34,083,649 bytes.

- [Row 17: CMS Medicaid opioid prescribing rates by geography](access_test/row_17/research_20261203T022819Z-35c5d659_ab406352a3c5/record.md). Ready. The public CMS API returned 1,338 opioid claims among 90,186 Medicaid claims for beneficiaries in Autauga County in 2024. The released rate is 1.48 per 100 claims. The CMS product pages returned JavaScript shells and the CSV HEAD supplied no usable size. Use the resources API (41,882,695 bytes). If selected, verify county coverage, suppression markers and superseded releases.

[`access_test/progress.json`](access_test/progress.json) indexes investigated rows. [`access_test/SUMMARY.md`](access_test/SUMMARY.md) lists all 61 candidates. Rows 18 through 61 remain untested. Two suggested extensions remain uninvestigated: rows 36 and 46.

## Recovery

The previous run stopped on the HUD User API token exposure in `da57bab`. The CDC WONDER access test was unfinished when it stopped. Luke's override at `e777b95` authorizes continuation without rewriting history or requiring replacement. Merged both branches. Use the environment variable `HUD_API_TOKEN` for the authorized HUD User API test. Do not record its value.

## Access problems and next technical steps

- **HUD-USPS ZIP Code Crosswalk:** the terms, API guide and file selector returned empty HTTP 202 replies. Under Q-006 these are documentation gaps. The attempted release-list path `/hudapi/public/usps/list` returned a 60-byte JSON 404. The federal catalog search returned three unrelated titles. The [dated ZIP-to-county queries](access_test/row_04/record.md#hud-api-and-quarterly-coverage) worked for every requested quarter. Use the dated API, not the list path. If the source is selected, verify national enumeration and size during collection. The one-ZIP test does not establish either. No new permission or manual copy is needed.
- **HUD Continuum of Care boundary files:** GET requests to the [HUD Exchange GIS Tools index and policy page](access_test/row_05/record.md#later-national-archives) returned HTTP 404. Both robots addresses also returned HTTP 404 (no robots rule under Q-002). These replies do not establish file-specific notices. Two layer-level metadata URLs returned HTTP 404; the service-level metadata was readable. The [request log](access_test/row_05/requests/discovery.json) gives the other unsuccessful documentation leads. The unavailable pages do not block Q-007. All three national archive HEAD requests succeeded. They total 94,033,106 advertised bytes. No archive body was requested. If selected, download and hash the whole files during collection and check their dates, geography and notices. No manual page copy is needed. The separate Esri-hosted route remains unused; Q-007 does not change its terms.
- **NCHS Urban-Rural Classification Scheme for Counties:** the [CDC classification page and reuse policy](access_test/row_07/record.md#file-and-page-checks-under-q-004) returned HTTP 403. The [2013 methodology PDF request](access_test/row_07/requests/methodology-2013.json) also returned HTTP 403. The [route search](access_test/row_07/record.md#route-search) found outcome metadata, not a release inventory. These are documentation gaps. Q-008 authorizes download, use and public redistribution of both files. Both GETs passed validation. Exact release dates, file-specific citation wording and changes in classification criteria remain unverified. If selected, recheck the official documentation when accessible. Cite NCHS and the edition-specific file in the meantime. No manual action is needed.
- **CDC WONDER multiple cause of death:** the [eight droplet GETs](access_test/row_09/record.md#county-form-tests-after-authorization) returned HTTP 403, including the three form entry pages before consent. Those are still technical failures, not denials of permission. Q-005 authorizes use under CDC’s conditions. Q-010 accepts the [external browser tests](access_test/row_09/record.md#external-browser-test); the browser agreement and data-use captures are available. The index lists final 1999–2020 and 2018–2024 databases and provisional data from 2018 through last week. Only one county in 2019 was tested. At the next technical route check, recheck the public form from the droplet under the applicable rules. If selected, verify actual county-period coverage and release status. Do not infer missing or suppressed values. Unattended access and complete 2017–2025 coverage remain unverified. No new owner action is needed.
- **CDC provisional county overdose counts:** the [NCHS visualization, reuse page and policies page](access_test/row_10/record.md#request-log) returned HTTP 403. The CDC website robots reply was 403; the API documentation robots reply was 404. These are not prohibitions on the data portal API. Its public-domain license is readable, and Q-009 authorizes analysis and publication without implied endorsement. Both API tests returned HTTP 200. The CSV HEAD returned no usable size. No numerical archive for 2017–2019 ending months was verified. If selected, use the public data portal, measure the downloaded bytes and check county-period coverage and all source flags during collection. Do not treat earlier catalog dates as observations.
- **NCHS model-based county overdose rates:** the [NCHS visualization, materials page, policies page and website robots requests](access_test/row_11/record.md#request-log) returned HTTP 403. The CDC file-directory leads did not identify a model release. The CDC data portal declares the three county tables public domain. The linked non-endorsement condition is approved. Three legacy CSV header requests returned HTTP 410. Use the public resource API or version 3 exports. The three version 3 HEAD requests returned HTTP 200 but advertised no usable file sizes. Both API tests succeeded. If selected, measure actual sizes and check the current boundary vintage, later population denominators and county-year uniqueness in collection. The archived metadata do not verify every earlier numerical version. No 2022–2025 estimates were found in the tested series. No owner action is needed.
- **CDC provisional overdose counts by drug class:** the [three NCHS program addresses, CDC website robots address and two CDC policy pages](access_test/row_12/record.md#request-log) returned HTTP 403. The state methodology attachment returned HTTP 303 with no body; no redirect was followed. The state and regional portal profiles license the tables as public domain. The ordinary non-endorsement condition is approved. All six API queries returned HTTP 200. Both full CSV HEAD replies gave zero length despite nonempty API responses. The regional catalog coverage ends in March 2026, but the [84 returned month ends](access_test/row_12/evidence/region-periods.txt) stop in December 2025. The HHS catalog archives did not verify prior numerical vintages. If selected, recheck the technical notes, release history, regional territory coverage and observed periods. Measure the whole files in collection. No manual download or permission is needed.
- **NCHS provisional COVID-19 deaths by county:** the [NCHS program pages, CDC policies and CDC website robots address](access_test/row_13/record.md#request-log) returned five HTTP 403 replies. These are documentation gaps. The weekly table license is public domain and its ordinary non-endorsement condition is approved. All three public API queries worked. The CSV HEAD request advertised zero bytes despite the nonempty sample. The catalog's October 2022 coverage endpoint and the title’s “2020-present” both differ from the verified weeks. The HHS catalog archive lists historical updates, not verified earlier numerical files. If selected, use the CDC county-week API or export. Measure the whole file, check geographic vintage and earlier numerical releases, and retain nulls, notes and provisional labels. No further permission or manual copy is needed.

- **CDC opioid dispensing rates:** Ready under Q-011. The official 2018 archive returned 2,881 county rows in 50 states and the District of Columbia. The current CDC table GET returned HTTP 403. Check current access on a changed route, verify the method change and resolve conflicting labels before using the archived 2019 table. See the [access record](access_test/row_14/research_20261203T022819Z-35c5d659_76f17483a0d7/record.md).

- **CDC buprenorphine and naloxone dispensing rates:** Deferred under Q-012. Separate authorized buprenorphine and naloxone map GETs returned HTML denials (HTTP 403, 479 and 483 bytes). No separate browser documentation was located in the checkout. Inspect new browser provenance for an official export before another attempt. Do not substitute national observations. See the [access record](access_test/row_15/research_20261203T022819Z-35c5d659_adcdb67934bb/record.md).

- **CMS Medicare Part D opioid prescribing rates by geography:** the first data portal robots GET returned HTTP 302. The probe stopped three documentation actions locally until the linked rules returned HTTP 200. Three CMS.gov policy leads and one metadata search returned 404. The product, alternate product path, map lead and product API documentation returned only JavaScript shells. The HHS catalog search did not identify the product in the returned page. The current CMS catalog GET stopped at the 10 MB reader's size/length check without a saved body. Both catalog HEADs and the CSV HEAD returned no length. The [CMS version 1.1 catalog, API FAQ and government works notice](access_test/row_16/record.md#permission-and-attribution) establish the license; ordinary non-endorsement is approved. The resources API supplies the CSV size. All three data API tests passed. If selected, rediscover the dated file before collection; the legacy catalog is scheduled to retire March 31, 2027. Check county coverage, suppression markers and earlier release files. The year projection verifies observations, not historical publication vintages. No owner action is needed.

- **CMS Medicaid opioid prescribing rates by geography:** Ready. The public CMS API returned 1,338 opioid claims among 90,186 Medicaid claims for beneficiaries in Autauga County in 2024. The released rate is 1.48 per 100 claims. The CMS product pages returned JavaScript shells and the CSV HEAD supplied no usable size. Use the resources API (41,882,695 bytes). If selected, verify county coverage, suppression markers and superseded releases.

Luke’s operator controls at `0644590` approve ordinary attribution, source citation and non-endorsement conditions. Record and observe those conditions. They do not, on their own, require another permission request.

## In progress

Q-001 through Q-012 have been acted on. No owner-supplied access test evidence is awaiting review.

## Blocked work

No source waits for owner action. The two state dispensing tests remain technically deferred.

[Q-001](QUESTIONS.md#q-001-ruled) declines the separate Census Data API agreement for row 2. No Census API key is needed. Ask again only if a collection-period vintage exists only through the API. Collection waits for Luke to fix the source list.

## Next work

Test row 18, CMS Medicare Part D prescribers, alongside independent untouched candidates. It is the first untested candidate. The CDC WONDER droplet and coverage limitations remain separate technical work. Collection still waits for the fixed-source-list ruling.

<!-- substancenet-supervisor-status:start -->
## Supervisor Status

- **State:** running
- **Run:** 20261203T022819Z-35c5d659
- **Updated (UTC):** 2026-12-03T02:37:29.284265+00:00
- **Completed work units:** 0
- **Source progress:** 16/61 investigated; 14 Ready; 0 Deferred; 2 Needs Luke; 0 No route; 0 Out
- **Run report path:** results/20261203T022819Z-35c5d659.md
- **Run API estimate:** $1.787378
- **Project API estimate:** $64.472882

**Latest source investigations (subject to coordinator review)**

Row 14: complete. Applied Q-011 and recommend Ready on the authorized CDC Archives route. The original 2018 HTML returned HTTP 200 and contained 2,881 unique county records across all 50 states and the District of Columbia. Hash, size, and table checks passed. The current CDC page returned HTTP 403 and yielded no county data. Archive pages labeled 2016, 2017, and 2020 returned HTTP 200 headers only. The archived 2019 page was not requested because its year labels conflict. No separate signed-out browser documentation was found. The record identifies the 2019 geographic-attribution change noted in Q-011; the exact methods before and after the change remain unverified.
Row 15: complete. Applied Q-012 and tested the two CDC state dispensing series separately. The buprenorphine and naloxone map GET requests both returned HTTP 403. The original HTML denials were saved and their sizes and SHA-256 hashes verified. Neither response contained numerical data. No Q-012 browser documentation was found in either checkout. Recommend Deferred, not Needs Luke. Look for a CDC-hosted export in any subsequently available browser documentation before retrying.
Row 17: complete. Row 17 is recommended Ready. The public CMS API returned a 2024 Medicaid opioid prescribing rate of 1.48 opioid claims per 100 claims for beneficiaries in Autauga County, Alabama. The current release contains county observations for 2017–2024 and 2024 state-level rows for all 50 states and the District of Columbia. The catalog identifies one 41,882,695-byte CSV. Complete county coverage, superseded releases, and the literal suppression marker remain unverified. All 23 request records passed validation, and credential screening found no matches. No bulk data were downloaded or shared files edited.

**Reason**

Source workers returned evidence for coordinator review.

**Next action**

Review and register the imported evidence; continue with untouched sources.

<!-- substancenet-supervisor-status:end -->
