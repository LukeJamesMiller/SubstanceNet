# Candidate source access tests

A dash means that the row has not been tested. A result applies to the access test only.

| Row | Source | Kind of route | Barrier | Terms result | Test fetch | Collection period held | Size | Result | Questions |
|---|---|---|---|---|---|---|---|---|---|
| 1 | [Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](row_01/record.md) | Bulk file | None | Pass: attribution | Four HTTP 200 responses | Annual lists and change records cover 2017–2025; 2020 decennial list; 2022 Connecticut change | About 21 MiB on the national-file route | Ready | None |
| 2 | [Census county population estimates](row_02/record.md) | Bulk file; API for selected historical releases | None for files; API requires key and consent | Files pass: attribution. Alternate API agreement declined | Totals workbook and joint demographic CSV both HTTP 200; no API query | Annual July estimates for 2017–2025. Prior vintage and intercensal releases available | Main about 25 MiB; joint detail about 1,538 MiB; largest about 183 MiB | Ready | [Q-001](../QUESTIONS.md#q-001-ruled) (ruled; alternate API only) |
| 3 | [OMB metropolitan and micropolitan delineation files](row_03/record.md) | Bulk workbooks and bulletin PDFs | None | Workbooks pass: attribution. Government bulletins pass: public domain | July 2023 workbook and August 2017 bulletin both HTTP 200 | August 2017, April and September 2018, March 2020, July 2023; preceding July 2015 | Six workbooks: 2,338,230 bytes. Six bulletins: 13,379,954 bytes | Ready | None |
| 4 | [HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](row_04/record.md) | HUD API; alternate file form unverified; Census Bureau bulk files | HUD account, consent and environment token supplied. None for Census Bureau | HUD use and redistribution approved under Q-006; documentation gaps. Census Bureau passes: attribution | 37 single-ZIP JSON replies HTTP 200. 2010 Census Bureau text file HTTP 200; 2020 headers HTTP 200 | HUD: all 36 quarters of 2017–2025, plus 2016 Q4. Census Bureau: 2020 and preceding 2010 | HUD national size not stated. Two Census Bureau files: 13,395,346 bytes; largest 6,821,287 | Ready | [Q-002](../QUESTIONS.md#q-002-ruled); [Q-006](../QUESTIONS.md#q-006-ruled) |
| 5 | [HUD Continuum of Care boundary files](row_05/record.md) | Two HUD GIS APIs; national ZIP files; hosted API and exports | None on HUD GIS or the three authorized national archives. HUD Exchange documentation returned 404 | HUD GIS passes: public domain. ZIP archives approved under Q-007; file notices unread. Hosted service limits external use | Two polygon queries and six inventory replies HTTP 200. Three national ZIP headers HTTP 200; each file exceeds 10 MB | HUD GIS 2017–2022, with two vintages labeled 2022 and preceding 2016. National ZIP files labeled 2023, 2024 and 2025 | Historical service footprint roughly 0.95 GB. Three ZIP files total 94,033,106 bytes; largest 33,380,391 | Ready | [Q-003](../QUESTIONS.md#q-003-ruled); [Q-007](../QUESTIONS.md#q-007-ruled) (2023–2025 national archives) |
| 6 | [Census Gazetteer county file](row_06/record.md) | Bulk national ZIP or state text file | None | Pass: attribution | 2025 District of Columbia file HTTP 200; one county equivalent | Annual 2017–2025, with 2016 preceding | Ten national archives: 1,406,148 bytes; largest 141,681 | Ready | None |
| 7 | [NCHS Urban-Rural Classification Scheme for Counties](row_07/record.md) | Two CDC bulk files | None | Q-008 authorizes use and public redistribution. Public documentation returned HTTP 403 | Two HTTP 200 GETs. Workbook: 3,149 unique county codes. CSV: 3,156 unique state-and-county pairs | Editions labeled 2013 (preceding) and 2023 (in-period). Publication dates not verified. No annual series | 341,380 bytes total; largest 180,735 | Ready | [Q-004](../QUESTIONS.md#q-004-ruled); [Q-008](../QUESTIONS.md#q-008-ruled) |
| 8 | [HIDTA county designations](row_08/record.md) | Federal Register files, congressional reports, agency releases; current map and list | None for federal publications. Alternate GovInfo API needs a key | Federal publications pass: public domain. No redistribution grant found for assistance-center site | 2024 notice, 2021 report and 2025 announcement all HTTP 200 | Nine in-period addition notices; April 2016 preceding. Report editions found for 2021, 2023, 2024. September 2025 announcement. No complete dated baseline verified | About 7.20 MB on identified routes; largest measured in-period report 2,405,181 bytes | Ready | None |
| 9 | [CDC WONDER multiple cause of death](row_09/record.md) | County web form | Consent in external browser. Droplet entries returned HTTP 403 | CDC data-use conditions accepted under Q-005 | Three validated external TSV exports for one county in 2019, one per cause selection | Index lists final databases spanning 2017–2024 and provisional data including 2025. Only 2019 tested | Tests total 16,408 bytes; largest 5,723. Whole-period size not stated | Ready | [Q-005](../QUESTIONS.md#q-005-ruled); [Q-010](../QUESTIONS.md#q-010-ruled) |
| 10 | [CDC provisional county overdose counts](row_10/record.md) | API; CSV export; county dashboard | None on tested API | Public domain; non-endorsement accepted | HTTP 200: one county-period (385 bytes) and 75 ending dates (5,101 bytes) | 72 month ends, January 2020–December 2025. No 2017–2019 ending months in live table | Conservative uncompressed CSV subtotal: 25.3 MB in scope; 27.0 MB for whole current table | Ready | [Q-009](../QUESTIONS.md#q-009-ruled) |
| 11 | [NCHS model-based county overdose rates](row_11/record.md) | County API; version 3 CSV export | None | Public domain; approved non-endorsement condition | HTTP 200: one county-year (287 bytes) and 51 state-level record counts (2,203 bytes) | Annual numerical estimates for 2017–2021; none for 2022–2025. Older editions publish rate ranges | Current CSV estimate: 2.05 MB in scope; 7.81 MB whole. About 15.3 MB across three whole tables | Ready | None |
| 12 | [CDC provisional overdose counts by drug class](row_12/record.md) | Two public APIs and CSV exports | None | Public domain; approved non-endorsement condition | HTTP 200: one state-period (two indicators), one region-period-drug and four record inventories | State: all 108 ending months in 2017–2025. Region: all 84 in 2019–2025 | Estimated CSVs: 15.37 MB in scope; 19.27 MB whole; largest 17.94 MB | Ready | None |
| 13 | [NCHS provisional COVID-19 deaths by county](row_13/record.md) | Public API and CSV export | None | Public domain; approved non-endorsement condition | HTTP 200: one county-week and two record inventories | 170 week ends, January 4, 2020 to April 1, 2023 | Estimated 129 MB whole, all in scope | Ready | None |
| 14 | [CDC opioid dispensing rates](row_14/research_20261203T022819Z-35c5d659_76f17483a0d7/record.md) | Official archive HTML; live map | None | Q-011 authorized | 2018 table HTTP 200; current map HTTP 403 | 2018 numerical; 2017 and 2020 headers; current descriptions 2019–2024 | 281,154 bytes tested | Ready | [Q-011](../QUESTIONS.md#q-011-ruled) |
| 15 | [CDC buprenorphine and naloxone dispensing rates](row_15/research_20261203T022819Z-35c5d659_adcdb67934bb/record.md) | Two state web tables | None documented | Q-012 authorized | Both GETs HTTP 403 | Map descriptions: 2019–2024; no verified observations | Not stated | Deferred | [Q-012](../QUESTIONS.md#q-012-ruled) |
| 16 | [CMS Medicare Part D opioid prescribing rates by geography](row_16/record.md) | Public API and CSV; interactive map documented | None | Public domain; no implied endorsement | HTTP 200; Autauga County, 2024: 9.63 opioid claims per 100 Part D claims | Eight annual data years, 2017–2024; current file also holds 2013–2016 | 34,083,649 bytes (one cumulative CSV) | Ready | None |
| 17 | [CMS Medicaid opioid prescribing rates by geography](row_17/research_20261203T022819Z-35c5d659_ab406352a3c5/record.md) | API; CSV | None | Public domain; non-endorsement | One county-year HTTP 200; CSV headers only | 2017–2024 county observations in current release | 41,882,695-byte CSV | Ready | None |
| 18 | [CMS Medicare Part D prescribers](row_18/research_20261203T022819Z-35c5d659_70da8b8920f1/record.md) | Dated API; annual CSVs | None | Public domain; non-endorsement | 2024 sample HTTP 200; CSV HEAD only | 2017–2024; 2014 release announced in 2016 | 5,611,680,182 bytes for eight in-period CSVs | Ready | None |
| 19 | [SAMHSA NSDUH substate estimates](row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/record.md) | Published tables, definitions and shapefiles | No owner barrier established | Unverified; policy pages inaccessible | No file test; documented pages returned 403 | 2016–2018 metadata only; 2018–2020 withdrawn; 2021–2023 unverified | Not stated | Deferred | None |
| 20 | [SAMHSA Treatment Episode Data Set, admissions](row_20/research_20261203T022819Z-35c5d659_0d8801ba93bb/record.md) | Report tables; public-use study leads | File barrier unverified | Product terms unavailable | No numerical request; HTTP 403 on landing pages | 2017–2022 annual reports documented, not verified observations | Not stated | Deferred | None |
| 21 | [DEA NFLIS-Drug public data](row_21/research_20261203T022819Z-35c5d659_32f1cda76e12/record.md) | Annual ZIP; registered query system | None for ZIP; sign-in and agreement for query system | Fee condition on publications; query route prohibits commercial use | ZIP HEAD and premature GET 200; ZIP not published | 2017–2022 by data year; none later listed | 2,298,037 bytes for 2022; series size unknown | Needs Luke | [Q-013](../QUESTIONS.md#q-013-open) |
| 22 | [DEA ARCOS retail drug summary reports](row_22/research_20261203T022819Z-35c5d659_13c714513598/record.md) | Bulk PDF | None | Public domain | 2024 PDF HTTP 200; 178 pages | 2017–2025 reporting-year headers; four quarters observed in 2024 | 128,675,252 bytes across nine PDFs; largest 65,983,544 | Ready | None |
| 23 | [CBP nationwide drug seizures](row_23/research_20261203T022819Z-35c5d659_e09f04be5661/record.md) | Bulk CSV | None on tested file; two older CSV paths disallowed | Public domain; credit CBP | HTTP 200; 7,337 rows | FY2023–FY2025 observed; no FY2022 despite label | 778,350 bytes tested; six indexed CSVs total 5,762,869 | Ready | [Q-014](../QUESTIONS.md#q-014-open) (older editions only) |
| 24 | CDC AtlasPlus | — | — | — | Not tested | — | — | — | — |
| 25 | State drug policy dates, from PDAPS and from RAND-USC OPTIC | — | — | — | Not tested | — | — | — | — |
| 26 | CMS NPPES provider registry | — | — | — | Not tested | — | — | — | — |
| 27 | HRSA shortage area designations | — | — | — | Not tested | — | — | — | — |
| 28 | HRSA health center sites | — | — | — | Not tested | — | — | — | — |
| 29 | CMS Provider of Services file | — | — | — | Not tested | — | — | — | — |
| 30 | SAMHSA treatment facility listings | — | — | — | Not tested | — | — | — | — |
| 31 | HRSA Area Health Resources Files | — | — | — | Not tested | — | — | — | — |
| 32 | CDC PLACES | — | — | — | Not tested | — | — | — | — |
| 33 | Census Small Area Health Insurance Estimates | — | — | — | Not tested | — | — | — | — |
| 34 | BLS Local Area Unemployment Statistics | — | — | — | Not tested | — | — | — | — |
| 35 | BLS Quarterly Census of Employment and Wages | — | — | — | Not tested | — | — | — | — |
| 36 | BEA county personal income | — | — | — | Not tested | — | — | — | — |
| 37 | Census Small Area Income and Poverty Estimates | — | — | — | Not tested | — | — | — | — |
| 38 | Census County Business Patterns | — | — | — | Not tested | — | — | — | — |
| 39 | Census SNAP recipient estimates | — | — | — | Not tested | — | — | — | — |
| 40 | HUD Fair Market Rents | — | — | — | Not tested | — | — | — | — |
| 41 | FHFA House Price Index | — | — | — | Not tested | — | — | — | — |
| 42 | Census Building Permits Survey | — | — | — | Not tested | — | — | — | — |
| 43 | HUD Comprehensive Housing Affordability Strategy | — | — | — | Not tested | — | — | — | — |
| 44 | HUD Point-in-Time counts | — | — | — | Not tested | — | — | — | — |
| 45 | Eviction Lab | — | — | — | Not tested | — | — | — | — |
| 46 | FBI Crime Data Explorer | — | — | — | Not tested | — | — | — | — |
| 47 | ACS 5-year county tables | — | — | — | Not tested | — | — | — | — |
| 48 | CDC Social Vulnerability Index | — | — | — | Not tested | — | — | — | — |
| 49 | USDA rural-urban continuum codes | — | — | — | Not tested | — | — | — | — |
| 50 | FCC broadband data | — | — | — | Not tested | — | — | — | — |
| 51 | MIT Election Lab county presidential returns | — | — | — | Not tested | — | — | — | — |
| 52 | Joint Economic Committee social capital index | — | — | — | Not tested | — | — | — | — |
| 53 | Opportunity Insights Social Capital Atlas | — | — | — | Not tested | — | — | — | — |
| 54 | Census county adjacency file | — | — | — | Not tested | — | — | — | — |
| 55 | ACS county-to-county commuting flows | — | — | — | Not tested | — | — | — | — |
| 56 | LEHD origin-destination files | — | — | — | Not tested | — | — | — | — |
| 57 | IRS county-to-county migration | — | — | — | Not tested | — | — | — | — |
| 58 | ACS county-to-county migration flows | — | — | — | Not tested | — | — | — | — |
| 59 | FHWA National Highway System | — | — | — | Not tested | — | — | — | — |
| 60 | [Meta Social Connectedness Index](https://data.humdata.org/dataset/social-connectedness-index) | — | — | — | Not tested | — | — | — | — |
| 61 | NOAA county climate series (nClimDiv) | — | — | — | Not tested | — | — | — | — |

## What Luke must supply

One publication condition and one manual historical access route need owner decisions. No credential is requested.

| Source | What is needed | Where to get it | Environment variable | Question |
|---|---|---|---|---|
| DEA NFLIS-Drug public data | Decide whether to publish the signed-out archives at no charge, retaining the fee condition | [DEA citation guide](https://www.nflis.deadiversion.usdoj.gov/nflisdata/docs/2k17NFLISCitationsGuide.pdf) | None | [Q-013](../QUESTIONS.md#q-013-open) |
| CBP nationwide drug seizures | Decide whether to supply two historical releases and the dictionary by hand if selected | [CBP attachment list](https://www.cbp.gov/document/stats/nationwide-drug-seizures) | None | [Q-014](../QUESTIONS.md#q-014-open) |
