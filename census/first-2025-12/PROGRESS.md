# SubstanceNet census progress

Updated (UTC): 2026-12-13T01:54:24.486224+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T015332Z-census-a29a007b.

Sources fully assessed: **0/55**. Inventoried: 36/55. Data-bearing sources profiled: 0/54.
Artifacts inventoried: 14536; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Artifact evidence: 0/14536 applicable artifacts; products 0/5342; unfinished artifacts 14536; unfinished products 5342.
Failed: 0; blocked: 0; pending: 48; limited: 0.

Current activity: acquisition inventory: 7 sources active; 12 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T01:54:24.134622+00:00
Workers: 7/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7310106624 bytes; unreserved working RAM 1476331520 bytes; production free 91300749312 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 12, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7174758400, 'unreserved_bytes': 762753024, 'reserved_bytes': 5418258432, 'active_reservations': 7, 'workers_resident_bytes': 348430336, 'workers_cpu_seconds': 52.85371499999998, 'memory_yields': 0, 'operations': {'A:row-56:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 790291968, 'resident_bytes': 37081088, 'peak_resident_bytes': 37081088, 'cpu_seconds': 6.56, 'pid': 971872, 'virtual_bytes': 46186496, 'processes': 1, 'memory_allowance_bytes': 790291968, 'elapsed_seconds': 8.05}, 'A:row-35:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 764355072, 'resident_bytes': 34807808, 'peak_resident_bytes': 34807808, 'cpu_seconds': 0.48, 'pid': 972058, 'virtual_bytes': 44175360, 'processes': 1, 'memory_allowance_bytes': 764355072, 'elapsed_seconds': 2.299}, 'A:row-36:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 756023296, 'resident_bytes': 34795520, 'peak_resident_bytes': 34795520, 'cpu_seconds': 0.17, 'pid': 972065, 'virtual_bytes': 44290048, 'processes': 1, 'memory_allowa
Measured process resources: {'process_cpu_seconds': 61.824, 'parent_cpu_seconds': 8.87, 'process_cpu_equivalents': 2.931, 'process_resident_bytes': 410939392, 'parent_resident_bytes': 61906944, 'workers_resident_bytes': 349032448, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7174758400, 'unreserved_bytes': 763355136, 'reserved_bytes': 5418258432, 'active_reservations': 7, 'workers_resident_bytes': 349032448, 'workers_cpu_seconds': 52.95371499999998, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-25 | 56 LEHD origin-destination files |  | acquisition inventory | ?/?  | 8s ago | 37081088 / 790291968 bytes |
| A-37 | 35 BLS Quarterly Census of Employment and Wages |  | acquisition inventory | ?/?  | 2s ago | 34807808 / 764355072 bytes |
| A-38 | 36 BEA county personal income |  | acquisition inventory | ?/?  | 2s ago | 34795520 / 756023296 bytes |
| A-40 | 38 Census County Business Patterns |  | acquisition inventory | ?/?  | 1s ago | 34807808 / 776314368 bytes |
| A-41 | 39 Census SNAP recipient estimates |  | acquisition inventory | ?/?  | 0s ago | 137900032 / 776818176 bytes |
| A-42 | 40 HUD Fair Market Rents | 2016-26874.htm | inventory | 1/? assets | 0s ago | 34766848 / 774306816 bytes |
| A-43 | 41 FHFA House Price Index |  | acquisition inventory | ?/?  | 0s ago | 34873344 / 780148736 bytes |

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
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 769889280 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 764355072 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | inventoried | done | pending | 63 | 0 | Inventory complete. |
| 38 | Census County Business Patterns | Complete | running | pending | pending | 0 | 0 | Waiting for 775873536 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 776314368 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | running | pending | pending | 0 | 0 | Row 40: inventory 1 registered objects |
| 41 | FHFA House Price Index | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 776314368 working bytes; completed evidence stays on disk. |
| 42 | Census Building Permits Survey | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | pending | pending | pending | 0 | 0 | Waiting for 772626432 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Inventory complete. |
| 56 | LEHD origin-destination files | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Inventory complete. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Inventory complete. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Inventory complete. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Inventory complete. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: c7b34a86e8706b9a6b3f480840360291e4fecc5d at 2026-12-13T01:54:19.279582+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.6787.
