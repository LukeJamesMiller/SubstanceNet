# Proposed sources for the first SubstanceNet collection

**Recommendation for [Q-034](../QUESTIONS.md#q-034-open): select the 52 Ready rows below.** Leave row 31 out because its edition guides restrict reproduction. Hold the eight Deferred rows outside the first collection. Keep them on the candidate register for reconsideration if access changes. No source has been selected yet.

Of the 61 candidates investigated, 53 have an access assessment (52 Ready and one Out). Eight assessments remain incomplete. No individual access test awaits an owner ruling or handoff. The outstanding decision is the list itself.

## Include: 52 Ready sources

Ready means at least one route passed, not that every edition is retrievable or that the source covers every county and month. The links give the tested routes and their limitations. The proposal adds no filter, aggregation, substitution or geographic attribution. Existing source conditions and rulings remain in force.

| Row | Candidate | What the test established |
|---|---|---|
| 1 | [Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](row_01/record.md) | Four HTTP 200 responses |
| 2 | [Census county population estimates](row_02/record.md) | Totals workbook and joint demographic CSV both HTTP 200; no API query |
| 3 | [OMB metropolitan and micropolitan delineation files](row_03/record.md) | July 2023 workbook and August 2017 bulletin both HTTP 200 |
| 4 | [HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files](row_04/record.md) | 37 single-ZIP JSON replies HTTP 200. 2010 Census Bureau text file HTTP 200; 2020 headers HTTP 200 |
| 5 | [HUD Continuum of Care boundary files](row_05/record.md) | Two polygon queries and six inventory replies HTTP 200. Three national ZIP headers HTTP 200; each file exceeds 10 MB |
| 6 | [Census Gazetteer county file](row_06/record.md) | 2025 District of Columbia file HTTP 200; one county equivalent |
| 7 | [NCHS Urban-Rural Classification Scheme for Counties](row_07/record.md) | Two HTTP 200 GETs. Workbook: 3,149 unique county codes. CSV: 3,156 unique state-and-county pairs |
| 8 | [HIDTA county designations](row_08/record.md) | 2024 notice, 2021 report and 2025 announcement all HTTP 200 |
| 9 | [CDC WONDER multiple cause of death](row_09/record.md) | Three validated external TSV exports for one county in 2019, one per cause selection |
| 10 | [CDC provisional county overdose counts](row_10/record.md) | HTTP 200: one county-period (385 bytes) and 75 ending dates (5,101 bytes) |
| 11 | [NCHS model-based county overdose rates](row_11/record.md) | HTTP 200: one county-year (287 bytes) and 51 state-level record counts (2,203 bytes) |
| 12 | [CDC provisional overdose counts by drug class](row_12/record.md) | HTTP 200: one state-period (two indicators), one region-period-drug and four record inventories |
| 13 | [NCHS provisional COVID-19 deaths by county](row_13/record.md) | HTTP 200: one county-week and two record inventories |
| 14 | [CDC opioid dispensing rates](row_14/research_20261203T022819Z-35c5d659_76f17483a0d7/record.md) | 2018 table HTTP 200; current map HTTP 403 |
| 16 | [CMS Medicare Part D opioid prescribing rates by geography](row_16/record.md) | HTTP 200; Autauga County, 2024: 9.63 opioid claims per 100 Part D claims |
| 17 | [CMS Medicaid opioid prescribing rates by geography](row_17/research_20261203T022819Z-35c5d659_ab406352a3c5/record.md) | One county-year HTTP 200; CSV headers only |
| 18 | [CMS Medicare Part D prescribers](row_18/research_20261203T022819Z-35c5d659_70da8b8920f1/record.md) | 2024 sample HTTP 200; CSV HEAD only |
| 21 | [DEA NFLIS-Drug public data](row_21/research_20261203T022819Z-35c5d659_32f1cda76e12/record.md) | 2022 ZIP verified after authorization; original GET was premature |
| 22 | [DEA ARCOS retail drug summary reports](row_22/research_20261203T022819Z-35c5d659_13c714513598/record.md) | 2024 PDF HTTP 200; 178 pages |
| 23 | [CBP nationwide drug seizures](row_23/research_20261203T022819Z-35c5d659_e09f04be5661/record.md) | HTTP 200; 7,337 rows |
| 24 | [CDC AtlasPlus](row_24/research_20261203T022819Z-35c5d659_105df0643213/record.md) | Separate 2023 county HIV and state acute hepatitis C exports verified |
| 26 | [CMS NPPES provider registry](row_26/research_20261203T022819Z-35c5d659_2880855c15ca/record.md) | One current organization; three ZIP HEADs HTTP 200 |
| 27 | [HRSA shortage area designations](row_27/research_20261203T022819Z-35c5d659_5e9d2f028225/record.md) | Two October 2024 workbooks verified |
| 28 | [HRSA health center sites](row_28/research_20261203T022819Z-35c5d659_498793f20be4/record.md) | HTTP 200; 18,384 active sites |
| 29 | [CMS Provider of Services file](row_29/research_20261203T022819Z-35c5d659_c5757f3d645f/record.md) | One provider or laboratory for each file family in Q4 2025 |
| 32 | [CDC PLACES](row_32/research_20261203T022819Z-35c5d659_61f630071b82/record.md) | HTTP 200; six county prevalence estimates |
| 33 | [Census Small Area Health Insurance Estimates](row_33/research_20261203T022819Z-35c5d659_87ca2ee69467/record.md) | 2013 ZIP HTTP 200; 2024 header HTTP 200 |
| 36 | [BEA county personal income](row_36/research_20261203T022819Z-35c5d659_72465491415d/record.md) | Separate 2025 county income and GDP cells; CAINC35 owner upload verified offline |
| 37 | [Census Small Area Income and Poverty Estimates](row_37/research_20261203T022819Z-35c5d659_232b291b8bc1/record.md) | HTTP 200; one state and three county rows |
| 38 | [Census County Business Patterns](row_38/research_20261203T022819Z-35c5d659_7b3dd73e37cb/record.md) | Domestic header; 16,953 territory records |
| 39 | [Census SNAP recipient estimates](row_39/research_20261203T022819Z-35c5d659_34daddaa4e11/record.md) | CSV returned 3,214 geography records |
| 40 | [HUD Fair Market Rents](row_40/research_20261203T022819Z-35c5d659_592b2e656b75/record.md) | HTTP 200; five rents each for 60 areas in FY 2025 revision |
| 41 | [FHFA House Price Index](row_41/research_20261203T022819Z-35c5d659_b07f3f7247b1/record.md) | 106,252 county-year records |
| 42 | [Census Building Permits Survey](row_42/research_20261203T022819Z-35c5d659_992de5b12ed6/record.md) | Final 2025 file returned 3,029 county records |
| 43 | [HUD Comprehensive Housing Affordability Strategy](row_43/research_20261203T022819Z-35c5d659_a71e66695216/record.md) | One county; 3,221 features in count query |
| 44 | [HUD Point-in-Time counts](row_44/research_20261203T022819Z-35c5d659_f03954fab8a2/record.md) | 2025 DC-500 report returned 5,138 people on January 29 |
| 45 | [Eviction Lab](row_45/research_20261203T022819Z-35c5d659_c9ed6c0211b8/record.md) | Owner-supplied modeled estimates CSV: 59,717 county-years |
| 46 | [FBI Crime Data Explorer](row_46/research_20261203T022819Z-35c5d659_26c5d9302160/record.md) | 2024 arrest archive: 206 range headers only; Vermont 2024 incident ZIP: 1,504 suspected-drug rows |
| 47 | [ACS 5-year county tables](row_47/research_20261203T022819Z-35c5d659_7d56790aca18/record.md) | B08503 returned 3,199 county records |
| 48 | [CDC Social Vulnerability Index](row_48/research_20261203T022819Z-35c5d659_52da2aba29f6/record.md) | 2022 District of Columbia CSV verified |
| 49 | [USDA rural-urban continuum codes](row_49/research_20261203T022819Z-35c5d659_eb8f5910591a/record.md) | Both workbooks verified |
| 50 | [FCC broadband data](row_50/research_20261203T022819Z-35c5d659_04bab0d9fa1c/record.md) | One provider and technology in an Autauga County block |
| 51 | [MIT Election Lab county presidential returns](row_51/research_20261203T022819Z-35c5d659_7c8699b13d42/record.md) | Version 17 original TSV verified against publisher size and checksum |
| 52 | [Joint Economic Committee social capital index](row_52/research_20261203T022819Z-35c5d659_f57f008f87cd/record.md) | 3,142 county IDs; 2,992 index scores |
| 53 | [Opportunity Insights Social Capital Atlas](row_53/research_20261203T022819Z-35c5d659_dd1b5a43bce0/record.md) | County CSV returned HTTP 200 after one redirect |
| 54 | [Census county adjacency file](row_54/research_20261203T022819Z-35c5d659_844314f43248/record.md) | 18,958 directed neighbor pairs; ten counties without neighbors |
| 55 | [ACS county-to-county commuting flows](row_55/research_20261203T022819Z-35c5d659_7aa9bc56f9c5/record.md) | HTTP 200; validated 6,082,366-byte 2016–2020 workbook and 122,335 directed rows; seven workbook HEADs passed |
| 56 | [LEHD origin-destination files](row_56/research_20261203T022819Z-35c5d659_f745f545cc0e/record.md) | Wyoming 2024 auxiliary all-jobs file: 25,321 block pairs |
| 57 | [IRS county-to-county migration](row_57/research_20261203T022819Z-35c5d659_219f17b22c9a/record.md) | DC county inflow and outflow sheets returned |
| 58 | [ACS county-to-county migration flows](row_58/research_20261203T022819Z-35c5d659_9d41da024169/record.md) | Eight HTTP 200 headers; all exceed 10 MB |
| 59 | [FHWA National Highway System](row_59/research_20261203T022819Z-35c5d659_29babc761c0d/record.md) | One August 2025 polyline; original feature and metadata packaged together |
| 61 | [NOAA county climate series (nClimDiv)](row_61/research_20261203T022819Z-35c5d659_94c4d14ac47e/record.md) | Two HTTP 200 JSON exports for Autauga County, Alabama, December 2025: average temperature and precipitation. Four separate HTTP 200 bulk HEAD replies; no bulk body. |

The four suggested extensions stay with their parent products: demographic detail (2), alcohol-induced deaths and suicides (9), county GDP (36), and incident-file drug type and quantity (46). Row 36 includes historical CAINC35 detail through 2022, not a substitute for later missing years. Row 58 ends with the 2016–2020 county-pair edition. Row 50 has a passing historical Form 477 route, not verified rights or access for later Broadband Data Collection files.

A successful browser test does not prove unattended access (notably rows 9, 45 and 51). A successful current route does not prove historical observations (notably rows 26 and 28). Header-only tests establish file access, not the values inside. If selected, row 23 has a conditional manual handoff under Q-014. Rows 18, 29, 47, 50 and 56 have source-specific GitHub Release storage rulings. See the [access summary](SUMMARY.md) for coverage, sizes, terms and question references for every row.

## Exclude on terms: one Out source

**31. [HRSA Area Health Resources Files](row_31/research_20261203T022819Z-35c5d659_1c657481661a/record.md).** The 2024–2025 guide says, “Reproduction for reuse or resale is not authorized without the expressed permission of the Bureau.” The nine earlier guides also restrict reproduction. These file-specific conditions govern despite the general download notice. County workforce and facility supply from these files would be absent. No county data body was fetched.

## Hold outside the first collection: eight Deferred sources

None has a concrete new access attempt available now. The last column distinguishes what would enable a test from a route that already works. Omission would mean no observations from that source, not zero values or permission to substitute a different source.

| Row | Candidate | Remaining barrier | Data absent from the first collection under this proposal | New attempt available now? |
|---|---|---|---|---|
| 15 | [CDC buprenorphine and naloxone dispensing rates](row_15/research_20261203T022819Z-35c5d659_adcdb67934bb/record.md) | Separate current map GETs for both medicines returned HTTP 403. | Annual state buprenorphine and naloxone dispensing rates per 100 residents; the maps describe 2019–2024. | No. Wait for a verified official state-table export address or changed access. The supplied Q-012 notes document both CSV controls but no export URLs. |
| 19 | [SAMHSA NSDUH substate estimates](row_19/research_20261203T022819Z-35c5d659_d396bbe929ef/record.md) | SAMHSA returned HTTP 403 for the release index and edition-specific table and geography pages. No verified direct data link or reuse policy was obtained. The six HHS history entries contain no alternative first-party address. | Pooled substate substance-use and mental-health estimates and their region definitions. Metadata document 2016–2018; 2018–2020 was withdrawn and 2021–2023 remains unverified. | No. When an official attachment URL or changed access is available, check terms and test the smallest published substate table. |
| 20 | [SAMHSA Treatment Episode Data Set, admissions](row_20/research_20261203T022819Z-35c5d659_0d8801ba93bb/record.md) | SAMHSA product and terms pages returned HTTP 403. No numerical file URL was verified. The two HHS change records contain no alternate distribution. | Treatment admissions by primary substance. State reports are documented for 2017–2022; metro detail and later coverage are unverified. | No. Check the product terms and test a minimal file on discovery of a verified attachment or changed access. |
| 25 | [State drug policy dates, from PDAPS and from RAND-USC OPTIC](row_25/research_20261203T022819Z-35c5d659_e81f99eafd70/record.md) | PDAPS terms are non-commercial. The RAND project and terms pages returned 403; the USC partner page did not identify a dated release or applicable license. | State effective dates for naloxone access, Good Samaritan, prescription monitoring and cannabis laws. | No. Wait for a dated official OPTIC release address or changed RAND access. Do not substitute study replication files or repeat the tested links. |
| 30 | [SAMHSA treatment facility listings](row_30/research_20261203T022819Z-35c5d659_9645a24ca7ae/record.md) | The two annual directory pages and library search returned HTTP 403. No direct attachment or applicable license was verified. The two HHS change records contain no alternate distribution. | Historical treatment facility locations and the services offered. Catalog entries describe annual directories for 2017–2024; a current locator is not a historical directory. | No. Check a newly identified official annual attachment or changed access, verify its terms and size, and test the smallest directory file. |
| 34 | [BLS Local Area Unemployment Statistics](row_34/research_20261203T022819Z-35c5d659_f0b6a9e2fcce/record.md) | Both county file header requests returned HTTP 403. The API and interactive robots files prohibit automated requests. | Monthly county unemployment rates and labor-force estimates. | No. Test a newly verified first-party file link or changed file access after checking the host rules. |
| 35 | [BLS Quarterly Census of Employment and Wages](row_35/research_20261203T022819Z-35c5d659_1089209081ad/record.md) | Both official file headers returned HTTP 403. The data slice and API hosts disallow automated requests. | Quarterly county employment and wages by industry. | No. Check a newly verified official file link or changed file access under the applicable robots rules. |
| 60 | [Meta Social Connectedness Index](row_60/research_20261203T022819Z-35c5d659_408bb756f286/record.md) | Only the January 2026 HEAD succeeded. The three historical file requests returned HTTP 404. | County-pair Facebook friendship strengths in the August 2020 and October 2021 releases. January 2026 is not an in-period substitute. | No. Wait for a new publisher-confirmed historical file address or changed historical access. Do not repeat the failed URLs without a new lead. |
