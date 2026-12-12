# SubstanceNet census progress

Updated (UTC): 2026-12-12T23:03:08.285421+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261212T230004Z-census-ceaa95f9.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 18/54.
Artifacts inventoried: 66605/66605.
Tables described: 2638; schemas: 289; field definitions: 21652; finished stages: 1/6.
Native evidence: 10972/66605 applicable artifacts; products 454/21443; unfinished artifacts 55633; unfinished products 20989.
Failed: 5; blocked: 0; pending: 42; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 23 queued; 5 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **held**; packets 0/40; model calls 0/40. The shared ledger has an unresolved model request; no further charge is admitted.
Last useful progress (UTC): 2026-12-12T23:03:07.222151+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7518973952 bytes; unreserved working RAM 53775872 bytes; production free 132212015104 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 23, 'repair_targets': [], 'repair_running': False, 'failed_sources': [4, 5, 22, 27, 42], 'restarting_sources': [], 'stall_diagnosis_seconds': 300, 'memory_waiting_sources': [48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7526502400, 'unreserved_bytes': 71166464, 'reserved_bytes': 6400488960, 'active_reservations': 8, 'workers_resident_bytes': 287330304, 'workers_cpu_seconds': 416.0203089999999, 'memory_yields': 0, 'operations': {'B:row-1:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 794083328, 'resident_bytes': 39665664, 'peak_resident_bytes': 39665664, 'cpu_seconds': 27.6, 'pid': 953167, 'virtual_bytes': 49221632, 'processes': 1, 'memory_allowance_bytes': 794083328, 'elapsed_seconds': 61.287}, 'B:row-2:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 794083328, 'resident_bytes': 40067072, 'peak_resident_bytes': 40067072, 'cpu_seconds': 30.68, 'pid': 953170, 'virtual_bytes': 49569792, 'processes': 1, 'memory_allowance_bytes': 794083328, 'elapsed_seconds': 61.137}, 'B:row-18:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 798691840, 'resident_bytes': 34779136, 'peak_resident_bytes': 34779136, 'cpu_seconds': 30.95, 'pid': 95327
Measured process resources: {'process_cpu_seconds': 436.2, 'parent_cpu_seconds': 19.5, 'process_cpu_equivalents': 3.918, 'process_resident_bytes': 361000960, 'parent_resident_bytes': 73670656, 'workers_resident_bytes': 287330304, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7525679104, 'unreserved_bytes': 70343168, 'reserved_bytes': 6400488960, 'active_reservations': 8, 'workers_resident_bytes': 287330304, 'workers_cpu_seconds': 416.70030899999995, 'memory_yields': 0}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-01 | 1 Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | all-geocodes-v2015.xlsx | native profile | 0/66 assets | 1s ago | 39665664 / 794083328 bytes |
| B-02 | 2 Census county population estimates | PEP_2016_PEPANNCHG.ST05.zip.sidecar.json | native profile | 242/1352 assets | 1s ago | 40067072 / 794083328 bytes |
| B-07 | 18 CMS Medicare Part D prescribers | address-2019/part-004.jsonl.gz | stream native structure | 1835008/? decoded bytes | 1s ago | 34779136 / 798691840 bytes |
| B-04 | 24 CDC AtlasPlus |  | native tables, fields and coverage | ?/?  | 57s ago | 34123776 / 806918144 bytes |
| B-06 | 28 HRSA health center sites | 2023-03-22/Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx#xl/worksheets/sheet1.xml | stream native structure | 36093952/? decoded bytes | 2s ago | 37134336 / 796434944 bytes |
| B-05 | 43 HUD Comprehensive Housing Affordability Strategy |  | native tables, fields and coverage | ?/?  | 23s ago | 33996800 / 798589952 bytes |
| B-03 | 46 FBI Crime Data Explorer |  | native tables, fields and coverage | ?/?  | 9s ago | 33976320 / 805763584 bytes |
| B-08 | 47 ACS 5-year county tables |  | native tables, fields and coverage | ?/?  | 1s ago | 33587200 / 805923840 bytes |

## Issues and next actions

- **census-0001**: TypeError: unsupported operand type(s) for -: 'float' and 'NoneType' at substancenet_census_process.py:177 (execute_worker) Next: The shared ledger has an unresolved model request; no further charge is admitted.
- **census-0002**: TypeError: unsupported operand type(s) for -: 'float' and 'NoneType' at substancenet_census_process.py:177 (execute_worker) Next: The shared ledger has an unresolved model request; no further charge is admitted.
- **census-0003**: RuntimeError: CoC_GIS_National_Boundary_2023.zip#CoC_GIS_National_Boundary_2023/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 49 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023.zip; CoC_GIS_National_Boundary_2024.zip#CoC_GIS_National_Boundary_2024/CoC_GIS_National_Boundary/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2024.zip; CoC_GIS_National_Boundary_2025.zip#CoC_GIS_National_Boundary_2025/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2025.zip at substancenet_execution_census.py:1043 (source_worker) Next: The shared ledger has an unresolved model request; no further charge is admitted.
- **census-0004**: RuntimeError: ValueError: Native delimited row 2 has 30 fields; header has 29 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_42/2022islandareas.txt; ValueError: Native delimited row 2 has 30 fields; header has 29 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_42/2023islandareas.txt; ValueError: Native delimited row 2 has 30 fields; header has 29 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_42/2024islandareas.txt at substancenet_execution_census.py:1043 (source_worker) Next: The shared ledger has an unresolved model request; no further charge is admitted.
- **census-0005**: RuntimeError: ReaderUnavailable: A native body reader or exact retained schema is still required for private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-99ab115bcd67/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_census_inventory.py:1408 (profile_source) \| affected evidence: private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-99ab115bcd67/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body; ReaderUnavailable: A native body reader or exact retained schema is still required for private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-ef9540453a0a/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_census_inventory.py:1408 (profile_source) \| affected evidence: private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-ef9540453a0a/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_execution_census.py:1043 (source_worker) Next: The shared ledger has an unresolved model request; no further charge is admitted.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | running | done | pending | 66 | 0 | Row 1: native evidence complete for 0/66 assets; examined 0 |
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: native evidence complete for 242/1,352 assets; examined 250 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Native evidence complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | failed | done | pending | 118 | 0 | TypeError: unsupported operand type(s) for -: 'float' and 'NoneType' at substancenet_census_process.py:177 (execute_worker) |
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
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | profiled | done | done | 9 | 60 | Native evidence complete; shared analysis pending. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 40 | Native evidence complete; shared analysis pending. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 34 | Native evidence complete; shared analysis pending. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Reading native evidence: 1,835,008 decoded bytes |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | failed | done | pending | 237 | 2369 | RuntimeError: ReaderUnavailable: A native body reader or exact retained schema is still required for private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-99ab115bcd67/integration-fixture/access_test/row_22/research_20261203T022819Z-35c5d659_13c714513598/evidence/justice-policy.body at substancenet_census_inventory.py:1408 (profile_source) \| affected evidence: private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210 |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | running | done | pending | 25 | 0 | Inventory complete. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | failed | done | pending | 101 | 0 | TypeError: unsupported operand type(s) for -: 'float' and 'NoneType' at substancenet_census_process.py:177 (execute_worker) |
| 28 | HRSA health center sites | Complete with limitations | running | done | pending | 34 | 0 | Reading native evidence: 36,093,952 decoded bytes |
| 29 | CMS Provider of Services file | Complete with limitations | inventoried | done | pending | 991 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 32 | CDC PLACES | Complete | inventoried | done | pending | 30 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | inventoried | done | pending | 85 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | inventoried | done | pending | 79 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | inventoried | done | pending | 1147 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | inventoried | done | pending | 220 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | inventoried | done | pending | 63 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | inventoried | done | pending | 148 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | inventoried | done | pending | 10 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | inventoried | done | pending | 361 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 34 | Native evidence complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | failed | done | pending | 40 | 53 | RuntimeError: ValueError: Native delimited row 2 has 30 fields; header has 29 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_42/2022islandareas.txt; ValueError: Native delimited row 2 has 30 fields; header has 29 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_42/2023islandareas.txt; ValueError: Native delimited row 2 has 30 fields; header has 29 at substancenet_census_readers.py:204 (t |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | running | done | pending | 511 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 549 | Native evidence complete; shared analysis pending. |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 87 | Native evidence complete; shared analysis pending. |
| 46 | FBI Crime Data Explorer | Complete with limitations | running | done | pending | 1955 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | inventoried | done | pending | 18440 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Waiting for 797875712 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: d758ddc68ac5a702b2ac820c46c57daac07debde at 2026-12-12T23:03:03.006549+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 98982913 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.2589.
