# SubstanceNet census progress

Updated (UTC): 2026-12-13T01:56:38.380695+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T015332Z-census-a29a007b.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 20/54.
Artifacts inventoried: 66605/66605.
Tables described: 2154; schemas: 260; field definitions: 19339; finished stages: 1/6.
Artifact evidence: 3751/66605 applicable artifacts; products 413/21377; unfinished artifacts 62854; unfinished products 20964.
Failed: 1; blocked: 0; pending: 47; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 26 queued; 1 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T01:56:38.337360+00:00
Workers: 7/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 6878085120 bytes; unreserved working RAM 769581568 bytes; production free 91265179648 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 26, 'repair_targets': [], 'repair_running': False, 'failed_sources': [28], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6614642688, 'unreserved_bytes': 935542784, 'reserved_bytes': 5469569024, 'active_reservations': 7, 'workers_resident_bytes': 1132646400, 'workers_cpu_seconds': 257.31656000000004, 'memory_yields': 0, 'operations': {'B:row-2:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 775393280, 'resident_bytes': 164847616, 'peak_resident_bytes': 177762304, 'cpu_seconds': 11.02, 'pid': 973296, 'virtual_bytes': 176668672, 'processes': 1, 'memory_allowance_bytes': 775393280, 'elapsed_seconds': 14.88}, 'B:row-5:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 775393280, 'resident_bytes': 163405824, 'peak_resident_bytes': 175775744, 'cpu_seconds': 6.63, 'pid': 973300, 'virtual_bytes': 174387200, 'processes': 1, 'memory_allowance_bytes': 775393280, 'elapsed_seconds': 15.191}, 'B:row-18:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 786438656, 'resident_bytes': 160325632, 'peak_resident_bytes': 176050176, 'cpu_seconds': 2.99, 'pi
Measured process resources: {'process_cpu_seconds': 281.567, 'parent_cpu_seconds': 23.56, 'process_cpu_equivalents': 4.058, 'process_resident_bytes': 1204273152, 'parent_resident_bytes': 71266304, 'workers_resident_bytes': 1133006848, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6614642688, 'unreserved_bytes': 935903232, 'reserved_bytes': 5469569024, 'active_reservations': 7, 'workers_resident_bytes': 1133006848, 'workers_cpu_seconds': 258.00656000000004, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-02 | 2 Census county population estimates | CC-EST2020-ALLDATA6-from-0175001.tsv.gz | native profile | 199/1352 assets | 0s ago | 164851712 / 775393280 bytes |
| B-05 | 5 HUD Continuum of Care boundary files | cart-2021-offset-0024.json.sidecar.json | native profile | 272/424 assets | 0s ago | 163405824 / 775393280 bytes |
| B-18 | 18 CMS Medicare Part D prescribers | address-2017/manifest.json | native profile | 0/150 assets | 0s ago | 160677888 / 786438656 bytes |
| B-20 | 22 DEA ARCOS retail drug summary reports |  | inventory | 97626/97626 files | 5s ago | 160743424 / 772516864 bytes |
| B-26 | 29 CMS Provider of Services file |  | inventory | 97626/97626 files | 3s ago | 163782656 / 785107968 bytes |
| B-28 | 33 Census Small Area Health Insurance Estimates | sahie-2021-csv-cells.tsv.gz | native profile | 36/85 assets | 0s ago | 159793152 / 783109120 bytes |
| B-29 | 34 BLS Local Area Unemployment Statistics | county-01.csv.gz | native profile | 0/79 assets | 0s ago | 159752192 / 791609856 bytes |

## Issues and next actions

- **census-0001**: RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.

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
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | profiled | done | done | 66 | 116 | Native evidence complete; shared analysis pending. |
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: native evidence complete for 199/1,352 assets; examined 200 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Native evidence complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Native evidence complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | running | done | pending | 424 | 0 | Row 5: native evidence complete for 272/424 assets; examined 275 |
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
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Row 18: native evidence complete for 0/150 assets; examined 0 |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | running | done | pending | 237 | 0 | Reusing this launch's production-file inventory |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 97 | Native evidence complete; shared analysis pending. |
| 28 | HRSA health center sites | Complete with limitations | failed | done | pending | 34 | 197 | RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:1286 (source_worker) |
| 29 | CMS Provider of Services file | Complete with limitations | running | done | pending | 991 | 0 | Reusing this launch's production-file inventory |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | running | done | pending | 85 | 0 | Row 33: native evidence complete for 36/85 assets; examined 50 |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | running | done | pending | 79 | 0 | Row 34: native evidence complete for 0/79 assets; examined 0 |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | inventoried | done | pending | 1147 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | inventoried | done | pending | 220 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | inventoried | done | pending | 63 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | inventoried | done | pending | 148 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | inventoried | done | pending | 10 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | inventoried | done | pending | 361 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | inventoried | done | pending | 6 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 42 | Census Building Permits Survey | Complete with limitations | inventoried | done | pending | 40 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | inventoried | done | pending | 511 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | inventoried | done | pending | 7007 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | inventoried | done | pending | 40 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | inventoried | done | pending | 1955 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | inventoried | done | pending | 21675 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | inventoried | done | pending | 18440 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Waiting for 774908928 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 7a331f831afa088b3dbbcf8fceb9d18a02dbbd87 at 2026-12-13T01:56:33.107127+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 163840 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.6787.
