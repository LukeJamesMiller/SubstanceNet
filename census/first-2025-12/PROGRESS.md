# SubstanceNet census progress

Updated (UTC): 2026-12-13T01:53:42.017147+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T015332Z-census-a29a007b.

Sources fully assessed: **0/55**. Inventoried: 0/55. Data-bearing sources profiled: 0/54.
Artifacts inventoried: 0; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Artifact evidence: 0/0 applicable artifacts; products 0/0; unfinished artifacts 0; unfinished products 0.
Failed: 0; blocked: 0; pending: 47; limited: 0.

Current activity: acquisition inventory: 8 sources active; 47 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T01:53:40.205984+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7420547072 bytes; unreserved working RAM 69828608 bytes; production free 91353001984 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 47, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 22, 23, 24, 26, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7454863360, 'unreserved_bytes': 92123136, 'reserved_bytes': 6311288832, 'active_reservations': 8, 'workers_resident_bytes': 290725888, 'workers_cpu_seconds': 4.71, 'memory_yields': 0, 'operations': {'A:row-1:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 788911104, 'resident_bytes': 35147776, 'peak_resident_bytes': 35147776, 'cpu_seconds': 0.15, 'pid': 971151, 'virtual_bytes': 44175360, 'processes': 1, 'memory_allowance_bytes': 788911104, 'elapsed_seconds': 7.106}, 'A:row-2:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 788911104, 'resident_bytes': 34795520, 'peak_resident_bytes': 34795520, 'cpu_seconds': 0.52, 'pid': 971154, 'virtual_bytes': 44290048, 'processes': 1, 'memory_allowance_bytes': 788911104, 'elapsed_seconds': 7.071}, 'A:row-3:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 788911104, 'resident_bytes': 35225600, 'pe
Measured process resources: {'process_cpu_seconds': 6.16, 'parent_cpu_seconds': 1.32, 'process_cpu_equivalents': 0.545, 'process_resident_bytes': 342777856, 'parent_resident_bytes': 51490816, 'workers_resident_bytes': 291287040, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7431475200, 'unreserved_bytes': 69296128, 'reserved_bytes': 6311288832, 'active_reservations': 8, 'workers_resident_bytes': 291287040, 'workers_cpu_seconds': 4.84, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-01 | 1 Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk |  | inventory | ?/?  | 2s ago | 35147776 / 788911104 bytes |
| A-02 | 2 Census county population estimates |  | inventory | ?/?  | 1s ago | 34795520 / 788911104 bytes |
| A-03 | 3 OMB metropolitan and micropolitan delineation files |  | inventory | ?/?  | 2s ago | 35225600 / 788911104 bytes |
| A-04 | 4 HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files |  | inventory | ?/?  | 2s ago | 34848768 / 788911104 bytes |
| A-05 | 5 HUD Continuum of Care boundary files |  | inventory | ?/?  | 2s ago | 34840576 / 788911104 bytes |
| A-06 | 6 Census Gazetteer county file |  | inventory | 14288/? files | 2s ago | 46411776 / 788911104 bytes |
| A-07 | 7 NCHS Urban-Rural Classification Scheme for Counties |  | inventory | ?/?  | 2s ago | 35065856 / 788911104 bytes |
| A-08 | 8 HIDTA county designations |  | inventory | ?/?  | 2s ago | 34951168 / 788911104 bytes |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

## Live owner controls

Requested revision: 63d4b442c5ec64ef53633f1c457bb20173ccd1201b00a85275a4e84e237fb9cf.
Applied revision: 63d4b442c5ec64ef53633f1c457bb20173ccd1201b00a85275a4e84e237fb9cf.
Open questions: none.
Edit [OVERRIDES.md](../../OVERRIDES.md) or answer [QUESTIONS.md](../../QUESTIONS.md). The running agent acknowledges applied changes. Local controls take precedence until cleared.

| Effective setting | Value |
|---|---|
| action | run |
| budget_usd | 10.0 |
| controls_seconds | 15.0 |
| github_seconds | 300.0 |
| max_model_calls | unlimited |
| max_probes | 0 |
| max_repair_packets | unlimited |
| max_workers | 8 |
| metadata_max_mib | 0.0 |
| probe_minutes | 0.0 |
| probe_read_mib | 0.0 |
| profile_read_gib | 0.0 |
| project_budget_usd | 650.0 |
| reasoning_effort | low |
| repair_max_input_bytes | 120000 |
| repair_max_output_tokens | 5000 |
| repair_minutes | unlimited |
| repair_request_seconds | 120.0 |
| repair_shell_seconds | 120.0 |
| reserve_gb | 5.0 |
| sample_bytes | 2097152 |
| sample_rows | 1000 |
| shell_seconds | 30.0 |
| worker_stall_seconds | 300.0 |
| workers | auto |

Control errors: none


## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 2 | Census county population estimates | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 6 | Census Gazetteer county file | Complete | running | pending | pending | 0 | 0 | Inventoried 14,288 production filesystem entries |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 8 | HIDTA county designations | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | pending | pending | pending | 0 | 0 | Approved annual and monthly county exports. Source zeros and suppression retained; 2025 provisional. Existing TSV originals are directly usable. |
| 10 | CDC provisional county overdose counts | Complete with limitations | pending | pending | pending | 0 | 0 | Retain the collected county series. January 2017–December 2019 ending months remain unavailable on the tested recovery routes. Closed for this version under the owner's final collection instruction; no new search or coverage claim. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | pending | pending | pending | 0 | 0 | NCHS ends in 2021. The [CDC supplement](cdc-miov/README.md) adds 9,423 county-years for overdose in 2022–2024. Intent coverage and rate methods differ. Its June 2025–May 2026 period is not calendar 2025. |
| 12 | CDC provisional overdose counts by drug class | Complete | pending | pending | pending | 0 | 0 | Both state and regional API resources reconstructed. The regional series starts later. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | pending | pending | pending | 0 | 0 | All six pages reconstructed, including the suppression footnote. The published series ends in 2023. |
| 14 | CDC opioid dispensing rates | Complete with limitations | pending | pending | pending | 0 | 0 | [County table reconstruction](cdc-opioid-dispensing/closure/disposition.md) covers 2017–2024. Geography changes from pharmacy to prescriber location in 2019. No verified 2025 observations. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | pending | pending | pending | 0 | 0 | Both 2019–2024 state products reconstruct. The [county search](cdc-treatment-dispensing/coverage.md) found a 2018 map image and urban-rural comparisons, not a numerical county release. No state observations for 2017, 2018 or 2025. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | pending | pending | pending | 0 | 0 | [Medicare county observations](../snapshots/first-2025-12/row_16/geographic-coverage.json) span 2013–2024. Geography follows the prescriber. CMS does not distinguish suppression from other blank measures. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | pending | pending | pending | 0 | 0 | [Medicaid county observations](../snapshots/first-2025-12/row_17/geographic-coverage.json) span 2016–2024. Geography follows the beneficiary. Earlier records are not county rates; blank measures cannot be assigned a specific suppression reason. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | pending | pending | pending | 0 | 0 | All eight cataloged 2017–2024 originals are public (5,611,680,182 bytes). Their address tables reconstruct 10,280,914 provider-year records. Each annual manifest checks 84 field names against the CMS dictionary. Prescriber ZIPs and the source disclosure flags remain native. No 2025 edition was verified; no county allocation or missing year was inferred. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | pending | pending | pending | 0 | 0 | All 16 approved annual ZIPs cover 2007–2022. The [catalog check](dea-nflis/ROW_21_RECOVERY.md) found no 2023–2025 annual state data ZIP. Other reports are not substitutes. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | pending | pending | pending | 0 | 0 | [All 66 reports reconstructed](dea-arcos/closure.md). DEA omitted buprenorphine from 2024 and 2025. |
| 23 | CBP nationwide drug seizures | Complete | pending | pending | pending | 0 | 0 | Six CSVs and the dictionary integrated. Observations begin in October 2018, not January 2017. |
| 24 | CDC AtlasPlus | Complete with limitations | pending | pending | pending | 0 | 0 | [County HIV diagnoses](cdc-atlasplus/county-map/README.md): 29,097 county-years for 2017–2025. The preliminary 2025 records have no numerical rates or denominators. No uniform county vintage is verified. Separate state acute hepatitis C tables cover 2017–2023. |
| 26 | CMS NPPES provider registry | Excluded from first version | pending | pending | pending | 0 | 0 | No study-period raw monthly original was obtainable through the bounded CMS/NBER source discovery and access pass. Row 26 is excluded from this first version on recorded technical access/availability evidence, not on a restriction inferred from NBER boilerplate. |
| 27 | HRSA shortage area designations | Complete with limitations | pending | pending | pending | 0 | 0 | All 11 recovered archive targets are integrated as undated evidence. The usable primary-care and mental-health observations remain dated 2024-10-15; no additional historical or 2025 observation date was established. Archive dates are not observation dates. |
| 28 | HRSA health center sites | Complete with limitations | pending | pending | pending | 0 | 0 | Use the verified point-in-time inventories for 2021–2025. Do not infer intervening dates or 2017–2020 observations. Earlier unverified leads are deferred from this version; collected files are retained. |
| 29 | CMS Provider of Services file | Complete with limitations | pending | pending | pending | 0 | 0 | Recovered Q1 2025 QIES from its CMS versioned API; catalog CLIA filename not used. |
| 32 | CDC PLACES | Complete | pending | pending | pending | 0 | 0 | All six inventoried releases reconstructed. The earliest edition has no county ID; no substitute was assigned. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | The 12 CSV products reconstruct 4,064,208 records through estimate year 2024. The 2014 file predates 2017 by creation date; the date of publication remains unverified. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | pending | pending | pending | 0 | 0 | Nine Drive originals; all 6,154,704 county observations reconstructed. The county boundary vintage and pre-2017 release are unverified. Keep 2025 unavailable cells and shortened averages as published. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | pending | pending | pending | 0 | 0 | All 39,901 area CSVs for 2017–2025 reconstruct in 516 partitions (130,221,072 records). [Annual coverage and unmatched county-format codes](drive/qcew-coverage.json). The county vintage and dash disclosure code are unverified. N is a group disclosure marker, not a replacement for any published numeric cell. |
| 36 | BEA county personal income | Complete with limitations | pending | pending | pending | 0 | 0 | [Six iTable series](bea-county/coverage.md) cover 2017–2025. Detailed CAINC35 transfers end in 2022. Three CAINC30 broad categories remain separate, not replacements for missing detail. Connecticut changes geography in 2024. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | The December 10, 2026 release adds 2025 income and poverty observations. Native national text, 27-measure layout and reader are registered; earlier 2015–2024 outputs remain usable. Blanks and dots retain source meaning, and geography vintage is not inferred. |
| 38 | Census County Business Patterns | Complete | pending | pending | pending | 0 | 0 | All 20 inventoried county and island archives are registered. Latest verified data year is 2023. The current Census page gives no planned 2024 release date. |
| 39 | Census SNAP recipient estimates | Complete with limitations | pending | pending | pending | 0 | 0 | The [Census layout and catalog check](census-snap/closure.md) confirms July 2017–2023 observations. July 2024 and July 2025 remain absent. |
| 40 | HUD Fair Market Rents | Complete with limitations | pending | pending | pending | 0 | 0 | All ten national base schedules for FY 2017–2026 are registered and parsed. The [FY 2025 workbook](hud-fair-market-rents/archive-recovery/fy2025/README.md) closes the last gap. Standard fiscal dates do not establish local implementation dates. Native listings are not county assignments. |
| 41 | FHFA House Price Index | Complete with limitations | pending | pending | pending | 0 | 0 | The March 2026 workbook reconstructs all eight columns, including 25,103 county-year records for 2017–2025. The 2016 working papers link the current download page, not a dated predecessor. |
| 42 | Census Building Permits Survey | Complete with limitations | pending | pending | pending | 0 | 0 | [Annual county permits](../snapshots/first-2025-12/row_42/issues.json) cover 2015–2025. Balances of states are not individual counties. The 2025 coverage notes do not establish earlier reporting boundaries; the Puerto Rico metro valuation scale is unverified. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | pending | pending | pending | 0 | 0 | Four verified county ZIP editions added to the earlier 2013–2017, 2014–2018 and 2016–2020 windows. Available pooled windows now extend through 2019–2023. Native estimates, margins and geography remain distinct. No later pooled window is claimed. The 2018–2022 original county ZIP has no bundled dictionary; native column names and values are retained without inferred measure labels. |
| 44 | HUD Point-in-Time counts | Complete with limitations | pending | pending | pending | 0 | 0 | [All 3,486 available local reports parsed](hud-point-in-time/closure.md). Fourteen roster-derived addresses returned HTTP 404. The 2016 local predecessor data are unavailable on the tested routes. |
| 45 | Eviction Lab | Complete with limitations | pending | pending | pending | 0 | 0 | Use the collected national annual series and verified local observations with their geography caveats. Post-2018 local series are not nationwide county estimates. Open-ended searches for newer products are closed for this version. |
| 46 | FBI Crime Data Explorer | Complete with limitations | pending | pending | pending | 0 | 0 | All selected national arrest and incident archives. Drug observations retain agency geography and native quantity units; agencies are not assumed to be counties. |
| 47 | ACS 5-year county tables | Complete with limitations | pending | pending | pending | 0 | 0 | 21/21 native originals for the 2017–2023 editions are registered; 7/7 native county-reader descriptors are registered. Previously validated 2016 sequence pairs: 6344/6344; 2024 county tables: 1199/1199. Five-year pooled periods and estimates/margins remain separate. The 2021–2025 five-year edition is scheduled for January 2027 and is excluded from this first collection as unreleased. Unpublished 2015 staging is not unfinished study-period work. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | pending | pending | pending | 0 | 0 | Four county editions span 2016–2022; current publisher pages still identify 2022 as latest. National and jurisdiction rankings remain distinct. Two 2022 margin entries retain an unresolved source marker. |
| 49 | USDA rural-urban continuum codes | Complete | pending | pending | pending | 0 | 0 | Both workbooks reconstructed. Original 2013 release day remains unverified. |
| 50 | FCC broadband data | Complete with limitations | pending | pending | pending | 0 | 0 | All approved historical FCC editions in the saved inventory are registered. The reviewed public Socrata catalog ends in June 2021; no accessible later Form 477 original was established in this finite review. Later observations did exist. BDC uses different coverage units and is not a silent replacement. |
| 51 | MIT Election Lab county presidential returns | Complete | pending | pending | pending | 0 | 0 | The three approved version 17 originals are the entire scope. No earlier revisions due. |
| 52 | Joint Economic Committee social capital index | Complete | pending | pending | pending | 0 | 0 | The static workbook is reconstructed. No annual values inferred. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | pending | pending | pending | 0 | 0 | County file reconstructed; retain the license and both citations with any distribution. |
| 54 | Census county adjacency file | Complete | pending | pending | pending | 0 | 0 | Four inventoried editions reconstructed. No interpolated adjacency for unlisted years. |
| 55 | ACS county-to-county commuting flows | Complete | pending | pending | pending | 0 | 0 | Eight county-pair workbooks reconstructed. Survey windows are pooled periods. |
| 56 | LEHD origin-destination files | Complete with limitations | pending | pending | pending | 0 | 0 | 4,764 original archives and all 48 annual job-type county-flow tables are already registered for 2017–2024. Existing post-2020 collection is reused. Alaska and Michigan gaps and the unverified 2025 period remain explicit limitations; the stale progress description is reconciled with usable registered outputs. |
| 57 | IRS county-to-county migration | Complete with limitations | pending | pending | pending | 0 | 0 | Both county directions in all eight listed filing-year bundles reconstruct. The last pair is 2023–2024. The latest release published before January 2017 is unverified. |
| 58 | ACS county-to-county migration flows | Complete with limitations | pending | pending | pending | 0 | 0 | [21 reconstructed workbooks](acs-migration/closure.md). The final county-pair window is 2016–2020. No previous-state substitution under Q-025. |
| 59 | FHWA National Highway System | Complete | pending | pending | pending | 0 | 0 | Both authorized editions reconstructed with complete original metadata. No county overlay at collection. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | pending | pending | pending | 0 | 0 | All four [monthly tables](../snapshots/first-2025-12/row_61/monthly-table-issues.json) reconstruct. Each has 339,336 study-period county-months. No pre-2017 vintage verified; native NOAA codes are not Census codes. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 1a04f0564a7abd5a3342bd9e81a57177d3ee3db5 at 2026-12-13T01:53:36.917730+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.6787.
