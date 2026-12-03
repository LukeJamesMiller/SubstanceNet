# Candidate source access tests

A dash means that the row has not been tested. A result applies to the access test only.

| Row | Source | Kind of route | Barrier | Terms result | Test fetch | Collection period held | Size | Result | Questions |
|---|---|---|---|---|---|---|---|---|---|
| 1 | [Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](row_01/record.md) | Bulk file | None | Pass: attribution | Four HTTP 200 responses | Annual lists and change records cover 2017–2025; 2020 decennial list; 2022 Connecticut change | About 21 MiB on the national-file route | Ready | None |
| 2 | [Census county population estimates](row_02/record.md) | Bulk file; API for selected historical releases | None for files; API requires key and consent | Files pass: attribution. Alternate API agreement declined | Totals workbook and joint demographic CSV both HTTP 200; no API query | Annual July estimates for 2017–2025. Prior vintage and intercensal releases available | Main about 25 MiB; joint detail about 1,538 MiB; largest about 183 MiB | Ready | [Q-001](../QUESTIONS.md#q-001-ruled) (ruled; alternate API only) |
| 3 | [OMB metropolitan and micropolitan delineation files](row_03/record.md) | Bulk workbooks and bulletin PDFs | None | Workbooks pass: attribution. Government bulletins pass: public domain | July 2023 workbook and August 2017 bulletin both HTTP 200 | August 2017, April and September 2018, March 2020, July 2023; preceding July 2015 | Six workbooks: 2,338,230 bytes. Six bulletins: 13,379,954 bytes | Ready | None |
| 4 | [HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](row_04/record.md) | HUD API and file form (untested); Census Bureau bulk file | HUD account, consent and token supplied; manual copies of two public pages needed. None for Census Bureau | HUD unresolved. Census Bureau passes: attribution | HUD public pages: empty HTTP 202. No API data request. 2010 Census Bureau text file HTTP 200; 2020 headers HTTP 200 | HUD quarters unverified. Census Bureau 2020, with 2010 preceding | HUD unknown. Two Census Bureau files: 13,395,346 bytes; largest 6,821,287 | Needs Luke | [Q-002](../QUESTIONS.md#q-002-ruled); [Q-006](../QUESTIONS.md#q-006-open) |
| 5 | [HUD Continuum of Care boundary files](row_05/record.md) | Two HUD GIS APIs; national ZIP files; hosted API and exports | None on HUD GIS. HUD Exchange file notices not readable on droplet | HUD GIS passes: public domain. ZIP notices unresolved. Hosted service limits external use | Two polygon queries and six inventory replies HTTP 200. Three national ZIP headers HTTP 200; each file exceeds 10 MB | HUD GIS 2017–2022, with two vintages labeled 2022 and preceding 2016. National ZIP files labeled 2023, 2024 and 2025 | Historical service footprint roughly 0.95 GB. Three ZIP files total 94,033,106 bytes; largest 33,380,391 | Ready | [Q-003](../QUESTIONS.md#q-003-ruled); [Q-007](../QUESTIONS.md#q-007-open) (later archives only) |
| 6 | [Census Gazetteer county file](row_06/record.md) | Bulk national ZIP or state text file | None | Pass: attribution | 2025 District of Columbia file HTTP 200; one county equivalent | Annual 2017–2025, with 2016 preceding | Ten national archives: 1,406,148 bytes; largest 141,681 | Ready | None |
| 7 | [NCHS Urban-Rural Classification Scheme for Counties](row_07/record.md) | Two CDC bulk files | Public documentation needed by hand; no credential | File terms unresolved; two public pages returned HTTP 403 | 2023 CSV and 2013 workbook both HTTP 200 to HEAD; no file body requested | Files labeled 2023 and 2013; release dates and complete inventory unverified | Two files: 341,380 bytes; largest 180,735 | Needs Luke | [Q-004](../QUESTIONS.md#q-004-ruled); [Q-008](../QUESTIONS.md#q-008-open) |
| 8 | [HIDTA county designations](row_08/record.md) | Federal Register files, congressional reports, agency releases; current map and list | None for federal publications. Alternate GovInfo API needs a key | Federal publications pass: public domain. No redistribution grant found for assistance-center site | 2024 notice, 2021 report and 2025 announcement all HTTP 200 | Nine in-period addition notices; April 2016 preceding. Report editions found for 2021, 2023, 2024. September 2025 announcement. No complete dated baseline verified | About 7.20 MB on identified routes; largest measured in-period report 2,405,181 bytes | Ready | None |
| 9 | [CDC WONDER multiple cause of death](row_09/record.md) | County web form | Three form entry pages returned HTTP 403; browser test requested | CDC use conditions authorized under Q-005; no agreement reached | No form submission or export for overdose by drug type, alcohol-induced deaths or suicides | 2021 use cited. Release coverage and status for 2017–2025 unverified | Not stated for county exports | Needs Luke | [Q-005](../QUESTIONS.md#q-005-ruled), [Q-010](../QUESTIONS.md#q-010-open) |
| 10 | [CDC provisional county overdose counts](row_10/record.md) | API; CSV export; county dashboard | Ruling on linked use condition. No credential requested | Public-domain declaration; linked non-endorsement condition | CSV HEAD: HTTP 200, no usable length. No county data GET | Month ends January 2020–December 2025 in scope. January 2015 in historical metadata only | Conservative uncompressed CSV subtotal: 25.3 MB in scope; 27.0 MB for whole current table | Needs Luke | [Q-009](../QUESTIONS.md#q-009-open) |
| 11 | [NCHS model-based county overdose rates](https://www.cdc.gov/nchs/data-visualization/drug-poisoning-mortality/index.htm) | — | — | — | Not tested | — | — | — | — |
| 12 | [CDC provisional overdose counts by drug class](https://www.cdc.gov/nchs/nvss/vsrr/drug-overdose-data.htm) | — | — | — | Not tested | — | — | — | — |
| 13 | NCHS provisional COVID-19 deaths by county | — | — | — | Not tested | — | — | — | — |
| 14 | [CDC opioid dispensing rates](https://www.cdc.gov/overdose-prevention/data-research/facts-stats/opioid-dispensing-rate-maps.html) | — | — | — | Not tested | — | — | — | — |
| 15 | [CDC buprenorphine and naloxone dispensing rates](https://www.cdc.gov/overdose-prevention/data-research/facts-stats/us-dispensing-rate-maps.html) | — | — | — | Not tested | — | — | — | — |
| 16 | [CMS Medicare Part D opioid prescribing rates by geography](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-opioid-prescribing-rates/medicare-part-d-opioid-prescribing-rates-by-geography) | — | — | — | Not tested | — | — | — | — |
| 17 | CMS Medicaid opioid prescribing rates by geography | — | — | — | Not tested | — | — | — | — |
| 18 | CMS Medicare Part D prescribers | — | — | — | Not tested | — | — | — | — |
| 19 | [SAMHSA NSDUH substate estimates](https://www.samhsa.gov/data/data-we-collect/nsduh-national-survey-drug-use-and-health/substate-releases) | — | — | — | Not tested | — | — | — | — |
| 20 | SAMHSA Treatment Episode Data Set, admissions | — | — | — | Not tested | — | — | — | — |
| 21 | [DEA NFLIS-Drug public data](https://www.nflis.deadiversion.usdoj.gov/publicDQSinfo.xhtml) | — | — | — | Not tested | — | — | — | — |
| 22 | DEA ARCOS retail drug summary reports | — | — | — | Not tested | — | — | — | — |
| 23 | [CBP nationwide drug seizures](https://www.cbp.gov/document/stats/nationwide-drug-seizures) | — | — | — | Not tested | — | — | — | — |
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

Luke authorized the three CDC WONDER county tests under Q-005. CDC refused the form requests. Q-010 concerns only the technical need for a browser test. Luke supplied the HUD User API credential for row 4. The test still needs public documentation, listed below. The national archive addresses for row 5 work. Only their public notices are needed. The two CDC county classification file addresses for row 7 also work, but the public documentation was refused. The tested Census Bureau and Office of Management and Budget file routes need no credentials.

| Source | What is needed | Where to get it | Environment variable | Question |
|---|---|---|---|---|
| HUD-USPS ZIP Code Crosswalk | Save the public API Terms of Service and crosswalk API documentation in a signed-out browser with each address and retrieval time. No data download. | [Terms](https://www.huduser.gov/portal/dataset/api-terms-of-service.html) and [API guide](https://www.huduser.gov/portal/dataset/uspszip-api.html) | `HUD_API_TOKEN` already supplied; not needed for the public pages | [Q-006](../QUESTIONS.md#q-006-open) |
| HUD Continuum of Care boundary files | Check the public notices for the 2023, 2024 and 2025 archives in a signed-out browser. Supply wording, addresses and retrieval time. No archive download. | [HUD Exchange GIS Tools](https://www.hudexchange.info/programs/coc/gis-tools/) and any reuse policy linked there | None | [Q-007](../QUESTIONS.md#q-007-open) |
| NCHS Urban-Rural Classification Scheme for Counties | Save the public policy and the classification page notices beside both file links. Include citations, release dates, addresses and retrieval times. No data download. | [CDC materials policy](https://www.cdc.gov/other/agencymaterials.html) and [classification page](https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html) | None | [Q-008](../QUESTIONS.md#q-008-open) |
| CDC provisional county overdose counts | Decide whether to proceed under the linked non-endorsement condition. No manual page or data retrieval requested. | [Dataset license](https://data.cdc.gov/api/views/gb4e-yj24.json) and [linked guidance](https://www.usa.gov/government-copyright) | None | [Q-009](../QUESTIONS.md#q-009-open) |
| CDC WONDER multiple cause of death | Follow the browser steps for three one-county, one-year exports. Save the accepted public terms, coverage, release status and original results with CDC notices intact. Report any refusal. | [CDC WONDER index](https://wonder.cdc.gov/mcd.html) and [data-use page](https://wonder.cdc.gov/datause.html) | None | [Q-010](../QUESTIONS.md#q-010-open) |
