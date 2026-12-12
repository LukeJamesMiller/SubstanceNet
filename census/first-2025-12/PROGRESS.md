# SubstanceNet census progress

Updated (UTC): 2026-12-12T18:48:01.931556+00:00
State: **running**. Stage: **F — future snapshots and cleanup proposal**.
Snapshot: first-2025-12. Run: 20261212T184143Z-census-1f19819f.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 54/54.
Artifacts inventoried: 66605/66605.
Tables described: 7663; schemas: 234; field definitions: 9452; finished stages: 3/6.
Failed: 0; blocked: 0; pending: 55; limited: 0.

Current activity: Writing source contributions, storage scenarios and proposed dispositions
Stop reason: none
Repair supervisor: **resolved**; packets 1/3; model calls 10/40. Repaired stage B completed for all 4 retried sources.
Last useful progress (UTC): 2026-12-12T18:48:01.686615+00:00
Workers: 0/4. Requested 8; CPU limit 4; RAM admission 12; available RAM 5719560192 bytes; production free 136743776256 bytes.

## Active workers

| Worker | Source | Artifact | Operation | Progress |
|---|---|---|---|---|
| — | — | — | Writing source contributions, storage scenarios and proposed dispositions | — |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | profiled | done | done | 66 | 82 | Assessing source contribution and recorded coverage |
| 2 | Census county population estimates | Complete with limitations | profiled | done | done | 1352 | 1768 | Measuring a bounded lossless string-column Parquet representation |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 35 | Assessing source contribution and recorded coverage |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 97 | Assessing source contribution and recorded coverage |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | profiled | done | done | 424 | 73 | Measuring a bounded lossless string-column Parquet representation |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 12 | Assessing source contribution and recorded coverage |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | profiled | done | done | 9 | 30 | Measuring a bounded lossless string-column Parquet representation |
| 8 | HIDTA county designations | Complete with limitations | profiled | done | done | 43 | 0 | Assessing source contribution and recorded coverage |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | profiled | done | done | 2275 | 0 | Assessing source contribution and recorded coverage |
| 10 | CDC provisional county overdose counts | Complete with limitations | profiled | done | done | 9 | 0 | Assessing source contribution and recorded coverage |
| 11 | NCHS model-based county overdose rates | Complete with limitations | profiled | done | done | 46 | 0 | Assessing source contribution and recorded coverage |
| 12 | CDC provisional overdose counts by drug class | Complete | profiled | done | done | 10 | 0 | Assessing source contribution and recorded coverage |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | profiled | done | done | 15 | 0 | Assessing source contribution and recorded coverage |
| 14 | CDC opioid dispensing rates | Complete with limitations | profiled | done | done | 21 | 0 | Assessing source contribution and recorded coverage |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | profiled | done | done | 9 | 0 | Assessing source contribution and recorded coverage |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 0 | Assessing source contribution and recorded coverage |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 0 | Assessing source contribution and recorded coverage |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | profiled | done | done | 150 | 84 | Assessing source contribution and recorded coverage |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 0 | Assessing source contribution and recorded coverage |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | profiled | done | done | 237 | 0 | Assessing source contribution and recorded coverage |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 0 | Assessing source contribution and recorded coverage |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 0 | Assessing source contribution and recorded coverage |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Assessing source contribution and recorded coverage |
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 20 | Assessing source contribution and recorded coverage |
| 28 | HRSA health center sites | Complete with limitations | profiled | done | done | 34 | 197 | Assessing source contribution and recorded coverage |
| 29 | CMS Provider of Services file | Complete with limitations | profiled | done | done | 991 | 1402 | Measuring a bounded lossless string-column Parquet representation |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 35 | Assessing source contribution and recorded coverage |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | profiled | done | done | 85 | 37 | Assessing source contribution and recorded coverage |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | profiled | done | done | 79 | 24 | Measuring a bounded lossless string-column Parquet representation |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | profiled | done | done | 1147 | 130 | Assessing source contribution and recorded coverage |
| 36 | BEA county personal income | Complete with limitations | profiled | done | done | 220 | 91 | Measuring a bounded lossless string-column Parquet representation |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | profiled | done | done | 63 | 4 | Assessing source contribution and recorded coverage |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 0 | Assessing source contribution and recorded coverage |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 0 | Assessing source contribution and recorded coverage |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 0 | Assessing source contribution and recorded coverage |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 0 | Assessing source contribution and recorded coverage |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 0 | Assessing source contribution and recorded coverage |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | profiled | done | done | 511 | 4940 | Assessing source contribution and recorded coverage |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 0 | Assessing source contribution and recorded coverage |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 2 | Assessing source contribution and recorded coverage |
| 46 | FBI Crime Data Explorer | Complete with limitations | profiled | done | done | 1955 | 0 | Assessing source contribution and recorded coverage |
| 47 | ACS 5-year county tables | Complete with limitations | profiled | done | done | 21675 | 53 | Assessing source contribution and recorded coverage |
| 48 | CDC Social Vulnerability Index | Complete with limitations | profiled | done | done | 437 | 0 | Assessing source contribution and recorded coverage |
| 49 | USDA rural-urban continuum codes | Complete | profiled | done | done | 11 | 0 | Assessing source contribution and recorded coverage |
| 50 | FCC broadband data | Complete with limitations | profiled | done | done | 36 | 36 | Assessing source contribution and recorded coverage |
| 51 | MIT Election Lab county presidential returns | Complete | profiled | done | done | 9 | 0 | Assessing source contribution and recorded coverage |
| 52 | Joint Economic Committee social capital index | Complete | profiled | done | done | 6 | 0 | Assessing source contribution and recorded coverage |
| 53 | Opportunity Insights Social Capital Atlas | Complete | profiled | done | done | 10 | 0 | Assessing source contribution and recorded coverage |
| 54 | Census county adjacency file | Complete | profiled | done | done | 15 | 19 | Assessing source contribution and recorded coverage |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Assessing source contribution and recorded coverage |
| 56 | LEHD origin-destination files | Complete with limitations | profiled | done | done | 18440 | 13 | Assessing source contribution and recorded coverage |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 193 | Assessing source contribution and recorded coverage |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 31 | Assessing source contribution and recorded coverage |
| 59 | FHWA National Highway System | Complete | profiled | done | done | 6958 | 0 | Assessing source contribution and recorded coverage |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | profiled | done | done | 27 | 3 | Assessing source contribution and recorded coverage |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 23d37a369589a2046dcf0e9977a55ac9ffeff1f5 at 2026-12-12T18:47:56.875974+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance reserved: 4294967244/4294967296 bytes. Reported profile reads: 3886879922 bytes.
Routine census model calls: 0; repair model calls: 10. Run estimate: USD 0.0912. Cumulative project estimate: USD 603.8631.
