# SubstanceNet census progress

Updated (UTC): 2026-12-13T02:05:56.826012+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T020306Z-census-4a16f176.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 26/54.
Artifacts inventoried: 66605/66605.
Tables described: 3077; schemas: 402; field definitions: 22586; finished stages: 1/6.
Artifact evidence: 4944/66605 applicable artifacts; products 715/21377; unfinished artifacts 61661; unfinished products 20662.
Failed: 5; blocked: 0; pending: 42; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 15 queued; 5 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **waiting_credentials**; packets 1/unlimited; model calls 0/unlimited. OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
Last useful progress (UTC): 2026-12-13T02:05:56.620135+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 6596878336 bytes; unreserved working RAM 133092864 bytes; production free 88916885504 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 15, 'repair_targets': [], 'repair_running': False, 'failed_sources': [5, 28, 33, 34, 37], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6591754240, 'unreserved_bytes': 56953856, 'reserved_bytes': 6207382528, 'active_reservations': 8, 'workers_resident_bytes': 1014759424, 'workers_cpu_seconds': 282.066023, 'memory_yields': 0, 'operations': {'B:row-2:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 777939456, 'resident_bytes': 166146048, 'peak_resident_bytes': 166146048, 'cpu_seconds': 14.48, 'pid': 979940, 'virtual_bytes': 177729536, 'processes': 1, 'memory_allowance_bytes': 777939456, 'elapsed_seconds': 24.174}, 'B:row-18:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 763665920, 'resident_bytes': 160878592, 'peak_resident_bytes': 160878592, 'cpu_seconds': 9.75, 'pid': 980091, 'virtual_bytes': 171917312, 'processes': 1, 'memory_allowance_bytes': 763665920, 'elapsed_seconds': 18.192}, 'B:row-29:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 771788288, 'resident_bytes': 164446208, 'peak_resident_bytes': 164446208, 'cpu_seconds': 6.45, 'pid': 980256, 'virtual_bytes': 1764270
Measured process resources: {'process_cpu_seconds': 306.136, 'parent_cpu_seconds': 23.92, 'process_cpu_equivalents': 3.842, 'process_resident_bytes': 1087119360, 'parent_resident_bytes': 72359936, 'workers_resident_bytes': 1014759424, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6591754240, 'unreserved_bytes': 56953856, 'reserved_bytes': 6207382528, 'active_reservations': 8, 'workers_resident_bytes': 1014759424, 'workers_cpu_seconds': 282.216023, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-02 | 2 Census county population estimates | CC-EST2020-ALLDATA6-from-0800001.tsv.gz | native profile | 224/1352 assets | 5s ago | 166146048 / 777939456 bytes |
| B-18 | 18 CMS Medicare Part D prescribers | address-2019/part-007.jsonl.gz | stream native structure | 180224/? decoded bytes | 3s ago | 160878592 / 763665920 bytes |
| B-26 | 29 CMS Provider of Services file | address-tables/iqies/2025-01-01/manifest.json | metadata profile | 100/991 assets | 5s ago | 164446208 / 771788288 bytes |
| B-30 | 35 BLS Quarterly Census of Employment and Wages | 2017-part-01173-values.csv.gz | native profile | 50/1147 assets | 0s ago | 163942400 / 781029376 bytes |
| B-31 | 36 BEA county personal income | companions/ND-schema.json | metadata profile | 100/220 assets | 6s ago | 160595968 / 786004992 bytes |
| B-38 | 43 HUD Comprehensive Housing Affordability Strategy |  | native tables, fields and coverage | ?/?  | 1s ago | 163880960 / 770913280 bytes |
| B-39 | 44 HUD Point-in-Time counts |  | native tables, fields and coverage | ?/?  | 0s ago | 34869248 / 772999168 bytes |
| B-40 | 45 Eviction Lab |  | native tables, fields and coverage | ?/?  | 0s ago | ? / 783042048 bytes |

## Issues and next actions

- **census-0001**: RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0002**: RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2015-csv.zip at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0003**: RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type.txt.sidecar.json; Native structure for acquired remote object la.data.64.County.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.data.64.County.txt.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0004**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est17all.txt at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0005**: RuntimeError: CoC_GIS_National_Boundary_2023.zip#CoC_GIS_National_Boundary_2023/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 49 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023.zip; CoC_GIS_National_Boundary_2024.zip#CoC_GIS_National_Boundary_2024/CoC_GIS_National_Boundary/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2024.zip; CoC_GIS_National_Boundary_2025.zip#CoC_GIS_National_Boundary_2025/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2025.zip at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.

## Live owner controls

Requested revision: e0f13735d7debea2ab2102955b2b83c04f7ff4c1cb29870a8c09cbff5b4f1c40.
Applied revision: e0f13735d7debea2ab2102955b2b83c04f7ff4c1cb29870a8c09cbff5b4f1c40.
Open questions: Q-046, Q-047.
Edit [OVERRIDES.md](../../OVERRIDES.md) or answer [QUESTIONS.md](../../QUESTIONS.md). The running agent acknowledges applied changes. Local controls take precedence until cleared.

| Effective setting | Value |
|---|---|
| action | run |
| budget_usd | 20.0 |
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
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | profiled | done | done | 66 | 116 | Native evidence complete; shared analysis pending. |
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: native evidence complete for 224/1,352 assets; examined 225 |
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
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | profiled | done | done | 9 | 60 | Native evidence complete; shared analysis pending. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 40 | Native evidence complete; shared analysis pending. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 34 | Native evidence complete; shared analysis pending. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Reading native evidence: 180,224 decoded bytes |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | profiled | done | done | 237 | 2369 | Native evidence complete; shared analysis pending. |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 97 | Native evidence complete; shared analysis pending. |
| 28 | HRSA health center sites | Complete with limitations | failed | done | pending | 34 | 197 | RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:1286 (source_worker) |
| 29 | CMS Provider of Services file | Complete with limitations | running | done | pending | 991 | 0 | Row 29: extracting retained schemas and field documentation |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | failed | done | pending | 85 | 37 | RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | failed | done | pending | 79 | 53 | RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | running | done | pending | 1147 | 0 | Row 35: native evidence complete for 50/1,147 assets; examined 50 |
| 36 | BEA county personal income | Complete with limitations | running | done | pending | 220 | 0 | Row 36: extracting retained schemas and field documentation |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | failed | done | pending | 63 | 131 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requ |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 117 | Native evidence complete; shared analysis pending. |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 83 | Native evidence complete; shared analysis pending. |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 183 | Native evidence complete; shared analysis pending. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 34 | Native evidence complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 111 | Native evidence complete; shared analysis pending. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | running | done | pending | 511 | 0 | Waiting for 768013312 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | running | done | pending | 7007 | 0 | Waiting for 772331520 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | running | done | pending | 40 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | inventoried | done | pending | 1955 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | inventoried | done | pending | 21675 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | inventoried | done | pending | 18440 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Waiting for 769763328 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: dfc92688a6285ba89aa1a394c74b6eddebb2ed65 at 2026-12-13T02:05:51.523038+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 687116 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.6787.
