# SubstanceNet census progress

Updated (UTC): 2026-12-12T21:12:19.375323+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261212T211151Z-census-bb2b3fa8.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 17/54.
Artifacts inventoried: 66605/66605.
Tables described: 2776; schemas: 282; field definitions: 21473; finished stages: 1/6.
Native evidence: 5450/66605 applicable artifacts; products 512/21444; unfinished artifacts 61155; unfinished products 20932.
Failed: 5; blocked: 0; pending: 42; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 24 queued; 5 unresolved failures. Agent reviewing rows 15.
Stop reason: none
Repair supervisor: **repairing**; packets 1/40; model calls 0/40. Census repair: development start
Last useful progress (UTC): 2026-12-12T21:12:19.227752+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); RAM admission 19; available RAM 5357092864 bytes; production free 133669105664 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 24, 'repair_targets': [15], 'repair_running': True, 'failed_sources': [5, 15, 22, 33, 34], 'restarting_sources': [], 'stall_diagnosis_seconds': 300}
Measured process resources: {'process_cpu_seconds': 30.78, 'process_cpu_equivalents': 1.138, 'process_resident_bytes': 2396745728, 'effective_cpu_count': 4.0, 'scope': 'census process including its worker threads; model/tool subprocesses excluded'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress |
|---|---|---|---|---|---|
| B-01 | 1 Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | all-geocodes-v2023.xlsx#xl/sharedStrings.xml | stream native structure | 180224/? decoded bytes | 4s ago |
| B-02 | 2 Census county population estimates | cc-est2025-syasex-24.csv | native profile | 1100/1352 assets | 0s ago |
| B-03 | 18 CMS Medicare Part D prescribers | address-2019/part-004.jsonl.gz | stream native structure | 8937472/? decoded bytes | 4s ago |
| B-06 | 27 HRSA shortage area designations | 2016-15678.htm | native profile | 0/101 assets | 12s ago |
| B-04 | 28 HRSA health center sites | 2022-01-21/Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx#xl/sharedStrings.xml | stream native structure | 81920/? decoded bytes | 7s ago |
| B-08 | 29 CMS Provider of Services file | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-56e18f91e8c2/qies-integration/files/snapshots/first-2025-12/row_29/address-tables/qies/2022-04-01/manifest.json | native profile | 499/991 assets | 0s ago |
| B-07 | 35 BLS Quarterly Census of Employment and Wages | 2018-part-00662-checks.json | metadata profile | 200/1147 assets | 7s ago |
| B-05 | 36 BEA county personal income | CAINC35.zip | native profile | 0/220 assets | 6s ago |

## Issues and next actions

- **census-0001**: RuntimeError: Native structure for acquired remote object state-buprenorphine-dispensing.json is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_15/manifest.json, snapshots/first-2025-12/row_15/state-buprenorphine-dispensing.json.sidecar.json; Native structure for acquired remote object state-naloxone-dispensing.json is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_15/manifest.json, snapshots/first-2025-12/row_15/state-naloxone-dispensing.json.sidecar.json at substancenet_execution_census.py:998 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0002**: RuntimeError: CoC_GIS_National_Boundary_2023.zip#CoC_GIS_National_Boundary_2023/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 49 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023.zip; CoC_GIS_National_Boundary_2024.zip#CoC_GIS_National_Boundary_2024/CoC_GIS_National_Boundary/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2024.zip; CoC_GIS_National_Boundary_2025.zip#CoC_GIS_National_Boundary_2025/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2025.zip at substancenet_execution_census.py:998 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0003**: RuntimeError: ReaderUnavailable: A native body reader or exact retained schema is still required for private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-99ab115bcd67/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_census_inventory.py:1337 (profile_source) \| affected evidence: private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-99ab115bcd67/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body; ReaderUnavailable: A native body reader or exact retained schema is still required for private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-ef9540453a0a/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_census_inventory.py:1337 (profile_source) \| affected evidence: private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-ef9540453a0a/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_execution_census.py:998 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0004**: RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type.txt.sidecar.json; Native structure for acquired remote object la.data.64.County.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.data.64.County.txt.sidecar.json at substancenet_execution_census.py:998 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0005**: RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2015-csv.zip at substancenet_execution_census.py:998 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | running | done | pending | 66 | 0 | Reading native evidence: 180,224 decoded bytes |
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: native evidence complete for 1,100/1,352 assets; examined 1,125 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Native evidence complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Native evidence complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | failed | done | pending | 424 | 129 | RuntimeError: CoC_GIS_National_Boundary_2023.zip#CoC_GIS_National_Boundary_2023/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 49 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023.zip; CoC_GIS_National_Boundary_2024.zip#CoC_GIS_National_Boundary_2024/CoC_GIS_National_Boundary/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File  |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 24 | Native evidence complete; shared analysis pending. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 8 | HIDTA county designations | Complete with limitations | profiled | done | done | 43 | 31 | Native evidence complete; shared analysis pending. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | profiled | done | done | 2275 | 47 | Native evidence complete; shared analysis pending. |
| 10 | CDC provisional county overdose counts | Complete with limitations | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | profiled | done | done | 46 | 90 | Native evidence complete; shared analysis pending. |
| 12 | CDC provisional overdose counts by drug class | Complete | profiled | done | done | 10 | 70 | Native evidence complete; shared analysis pending. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | profiled | done | done | 15 | 27 | Native evidence complete; shared analysis pending. |
| 14 | CDC opioid dispensing rates | Complete with limitations | profiled | done | done | 21 | 61 | Native evidence complete; shared analysis pending. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | failed | done | pending | 9 | 16 | RuntimeError: Native structure for acquired remote object state-buprenorphine-dispensing.json is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_15/manifest.json, snapshots/first-2025-12/row_15/state-buprenorphine-dispensing.json.sidecar.json; Native structure for acquired remote object state-naloxone-dispensing.json is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_ |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 40 | Native evidence complete; shared analysis pending. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 34 | Native evidence complete; shared analysis pending. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Reading native evidence: 8,937,472 decoded bytes |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | failed | done | pending | 237 | 2369 | RuntimeError: ReaderUnavailable: A native body reader or exact retained schema is still required for private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-99ab115bcd67/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_census_inventory.py:1337 (profile_source) \| affected evidence: private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210 |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | running | done | pending | 101 | 0 | Row 27: native evidence complete for 0/101 assets; examined 0 |
| 28 | HRSA health center sites | Complete with limitations | running | done | pending | 34 | 0 | Reading native evidence: 81,920 decoded bytes |
| 29 | CMS Provider of Services file | Complete with limitations | running | done | pending | 991 | 0 | Row 29: native evidence complete for 499/991 assets; examined 500 |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | failed | done | pending | 85 | 37 | RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | failed | done | pending | 79 | 53 | RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | running | done | pending | 1147 | 0 | Row 35: extracting retained schemas and field documentation |
| 36 | BEA county personal income | Complete with limitations | running | done | pending | 220 | 0 | Row 36: native evidence complete for 0/220 assets; examined 0 |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | inventoried | done | pending | 63 | 0 | Inventory complete. |
| 38 | Census County Business Patterns | Complete | inventoried | done | pending | 148 | 0 | Inventory complete. |
| 39 | Census SNAP recipient estimates | Complete with limitations | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 40 | HUD Fair Market Rents | Complete with limitations | inventoried | done | pending | 361 | 0 | Inventory complete. |
| 41 | FHFA House Price Index | Complete with limitations | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 42 | Census Building Permits Survey | Complete with limitations | inventoried | done | pending | 40 | 0 | Inventory complete. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | inventoried | done | pending | 511 | 0 | Inventory complete. |
| 44 | HUD Point-in-Time counts | Complete with limitations | inventoried | done | pending | 7007 | 0 | Inventory complete. |
| 45 | Eviction Lab | Complete with limitations | inventoried | done | pending | 40 | 0 | Inventory complete. |
| 46 | FBI Crime Data Explorer | Complete with limitations | inventoried | done | pending | 1955 | 0 | Inventory complete. |
| 47 | ACS 5-year county tables | Complete with limitations | inventoried | done | pending | 21675 | 0 | Inventory complete. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Inventory complete. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Inventory complete. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Inventory complete. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Inventory complete. |
| 56 | LEHD origin-destination files | Complete with limitations | inventoried | done | pending | 18440 | 0 | Inventory complete. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Inventory complete. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Inventory complete. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Inventory complete. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Inventory complete. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 78a879b64044bbcad3c4c5a9767aee5dc07ae6ef at 2026-12-12T21:12:13.721078+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 18303803 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 603.8631.
