# SubstanceNet census progress

Updated (UTC): 2026-12-13T13:50:55.119313+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T134952Z-census-bc69361c.

Sources fully assessed: **0/55**. Inventoried: 46/55. Data-bearing sources profiled: 0/54.
Artifacts inventoried: 19044; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Artifact evidence: 0/19044 applicable artifacts; products 0/2614; unfinished artifacts 19044; unfinished products 2614.
Failed: 0; blocked: 0; pending: 48; limited: 0.

Current activity: acquisition inventory: 8 sources active; 2 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T13:50:54.712791+00:00
Workers: 7/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 6670200832 bytes; unreserved working RAM 1356640768 bytes; production free 22979985408 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 2, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [53, 54], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6765596672, 'unreserved_bytes': 687447040, 'reserved_bytes': 4982985728, 'active_reservations': 7, 'workers_resident_bytes': 247013376, 'workers_cpu_seconds': 62.164538000000015, 'memory_yields': 0, 'operations': {'A:row-56:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 706068992, 'resident_bytes': 36270080, 'peak_resident_bytes': 36270080, 'cpu_seconds': 1.87, 'pid': 1268209, 'virtual_bytes': 46030848, 'processes': 1, 'memory_allowance_bytes': 706068992, 'elapsed_seconds': 8.191}, 'A:row-59:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 703759872, 'resident_bytes': 35823616, 'peak_resident_bytes': 35823616, 'cpu_seconds': 2.6, 'pid': 1268277, 'virtual_bytes': 44847104, 'processes': 1, 'memory_allowance_bytes': 703759872, 'elapsed_seconds': 4.814}, 'A:row-47:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 704672768, 'resident_bytes': 35885056, 'peak_resident_bytes': 35885056, 'cpu_seconds': 0.57, 'pid': 1268291, 'virtual_bytes': 44851200, 'processes': 1, 'memory_allowance_bytes': 704672768, 'elapsed_secon
Measured process resources: {'process_cpu_seconds': 75.255, 'parent_cpu_seconds': 13.09, 'process_cpu_equivalents': 2.055, 'process_resident_bytes': 317956096, 'parent_resident_bytes': 70942720, 'workers_resident_bytes': 247013376, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6765596672, 'unreserved_bytes': 687447040, 'reserved_bytes': 4982985728, 'active_reservations': 7, 'workers_resident_bytes': 247013376, 'workers_cpu_seconds': 62.164538000000015, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-43 | 56 LEHD origin-destination files |  | acquisition inventory | ?/?  | 8s ago | 36270080 / 706068992 bytes |
| A-46 | 59 FHWA National Highway System |  | acquisition inventory | ?/?  | 5s ago | 35823616 / 703759872 bytes |
| A-48 | 47 ACS 5-year county tables |  | acquisition inventory | ?/?  | 3s ago | 35885056 / 704672768 bytes |
| A-49 | 48 CDC Social Vulnerability Index |  | acquisition inventory | ?/?  | 3s ago | 35823616 / 716493824 bytes |
| A-50 | 49 USDA rural-urban continuum codes |  | acquisition inventory | ?/?  | 2s ago | 67399680 / 720005120 bytes |
| A-52 | 51 MIT Election Lab county presidential returns |  | acquisition inventory | ?/?  | 1s ago | 35811328 / 723181056 bytes |
| A-53 | 52 Joint Economic Committee social capital index |  | acquisition inventory | ?/?  | 0s ago | ? / 708804096 bytes |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

## Live owner controls

Requested revision: 01c5b5e9e7d01d9b9c1ca80a3738f07164283b1708b6c0c5f19c9cc82687678b.
Applied revision: 01c5b5e9e7d01d9b9c1ca80a3738f07164283b1708b6c0c5f19c9cc82687678b.
Open questions: none.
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
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | inventoried | done | pending | 66 | 0 | Inventory complete. |
| 2 | Census county population estimates | Complete with limitations | inventoried | done | pending | 1352 | 0 | Inventory complete. |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | inventoried | done | pending | 34 | 0 | Inventory complete. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | inventoried | done | pending | 118 | 0 | Inventory complete. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | inventoried | done | pending | 424 | 0 | Inventory complete. |
| 6 | Census Gazetteer county file | Complete | inventoried | done | pending | 24 | 0 | Inventory complete. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 8 | HIDTA county designations | Complete with limitations | inventoried | done | pending | 43 | 0 | Inventory complete. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | inventoried | done | pending | 2275 | 0 | Inventory complete. |
| 10 | CDC provisional county overdose counts | Complete with limitations | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | inventoried | done | pending | 46 | 0 | Inventory complete. |
| 12 | CDC provisional overdose counts by drug class | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 14 | CDC opioid dispensing rates | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | inventoried | done | pending | 150 | 0 | Inventory complete. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | inventoried | done | pending | 50 | 0 | Inventory complete. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | inventoried | done | pending | 237 | 0 | Inventory complete. |
| 23 | CBP nationwide drug seizures | Complete | inventoried | done | pending | 19 | 0 | Inventory complete. |
| 24 | CDC AtlasPlus | Complete with limitations | inventoried | done | pending | 25 | 0 | Inventory complete. |
| 26 | CMS NPPES provider registry | Excluded from first version | inventoried | done | pending | 266 | 0 | Inventory complete. |
| 27 | HRSA shortage area designations | Complete with limitations | inventoried | done | pending | 101 | 0 | Inventory complete. |
| 28 | HRSA health center sites | Complete with limitations | inventoried | done | pending | 34 | 0 | Inventory complete. |
| 29 | CMS Provider of Services file | Complete with limitations | inventoried | done | pending | 991 | 0 | Inventory complete. |
| 32 | CDC PLACES | Complete | inventoried | done | pending | 30 | 0 | Inventory complete. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | inventoried | done | pending | 85 | 0 | Inventory complete. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | inventoried | done | pending | 79 | 0 | Inventory complete. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | inventoried | done | pending | 1147 | 0 | Inventory complete. |
| 36 | BEA county personal income | Complete with limitations | inventoried | done | pending | 220 | 0 | Inventory complete. |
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
| 47 | ACS 5-year county tables | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 703348224 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 703348224 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | running | pending | pending | 0 | 0 | Waiting for 703348224 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Inventory complete. |
| 51 | MIT Election Lab county presidential returns | Complete | running | pending | pending | 0 | 0 | Waiting for 703348224 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | running | pending | pending | 0 | 0 | Waiting for 712512000 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | pending | pending | pending | 0 | 0 | Waiting for 712512000 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | pending | pending | pending | 0 | 0 | Waiting for 712512000 working bytes; completed evidence stays on disk. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Inventory complete. |
| 56 | LEHD origin-destination files | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 736166400 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Inventory complete. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Inventory complete. |
| 59 | FHWA National Highway System | Complete | running | pending | pending | 0 | 0 | Waiting for 719520768 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Inventory complete. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 92388b5d5e156bec1909a83d8d8161d0f499ef68 at 2026-12-13T13:50:49.596102+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 609.9345.
