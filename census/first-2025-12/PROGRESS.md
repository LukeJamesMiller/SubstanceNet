# SubstanceNet census progress

Updated (UTC): 2026-12-13T13:53:23.004813+00:00
State: **running**. Stage: **B — source metadata, sizes, types and temporal coverage**.
Snapshot: first-2025-12. Run: 20261213T134952Z-census-bc69361c.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 51/54.
Artifacts inventoried: 66605/66605.
Tables described: 91068; schemas: 3081; field definitions: 54418; finished stages: 1/6.
Artifact evidence: 19532/66605 applicable artifacts; products 2669/21363; unfinished artifacts 47073; unfinished products 18694.
Failed: 0; blocked: 0; pending: 52; limited: 0.

Current activity: source metadata, sizes, types and temporal coverage: 3 sources active; 0 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T13:53:21.323920+00:00
Workers: 3/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7334035456 bytes; unreserved working RAM 2456903680 bytes; production free 22576676864 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7281557504, 'unreserved_bytes': 3838941184, 'reserved_bytes': 2333218816, 'active_reservations': 3, 'workers_resident_bytes': 232779776, 'workers_cpu_seconds': 305.84177999999997, 'memory_yields': 0, 'operations': {'B:row-47:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 778234368, 'resident_bytes': 35913728, 'peak_resident_bytes': 35913728, 'cpu_seconds': 9.48, 'pid': 1269677, 'virtual_bytes': 44851200, 'processes': 1, 'memory_allowance_bytes': 778234368, 'elapsed_seconds': 25.703}, 'B:row-56:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 763700736, 'resident_bytes': 35848192, 'peak_resident_bytes': 35848192, 'cpu_seconds': 16.51, 'pid': 1269707, 'virtual_bytes': 44982272, 'processes': 1, 'memory_allowance_bytes': 763700736, 'elapsed_seconds': 24.341}, 'B:row-59:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 791283712, 'resident_bytes': 161017856, 'peak_resident_bytes': 201408512, 'cpu_seconds': 5.59, 'pid': 1269798, 'virtual_bytes': 172834816, 'processes': 1, 'memory_allowance_bytes': 791283712, 'elapsed_sec
Measured process resources: {'process_cpu_seconds': 342.262, 'parent_cpu_seconds': 35.51, 'process_cpu_equivalents': 3.096, 'process_resident_bytes': 311078912, 'parent_resident_bytes': 78299136, 'workers_resident_bytes': 232779776, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7284002816, 'unreserved_bytes': 3841386496, 'reserved_bytes': 2333218816, 'active_reservations': 3, 'workers_resident_bytes': 232779776, 'workers_cpu_seconds': 306.75178, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-14 | 47 ACS 5-year county tables |  | source metadata, sizes, types and temporal coverage | ?/?  | 26s ago | 35913728 / 778234368 bytes |
| B-17 | 56 LEHD origin-destination files |  | source metadata, sizes, types and temporal coverage | ?/?  | 24s ago | 35848192 / 763700736 bytes |
| B-20 | 59 FHWA National Highway System |  | inventory | 97626/97626 files | 1s ago | 161017856 / 791283712 bytes |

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
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | profiled | done | done | 66 | 116 | Source census metadata complete; shared analysis pending. |
| 2 | Census county population estimates | Complete with limitations | profiled | done | done | 1352 | 2039 | Source census metadata complete; shared analysis pending. |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Source census metadata complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Source census metadata complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | profiled | done | done | 424 | 180 | Source census metadata complete; shared analysis pending. |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 24 | Source census metadata complete; shared analysis pending. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | profiled | done | done | 9 | 30 | Source census metadata complete; shared analysis pending. |
| 8 | HIDTA county designations | Complete with limitations | profiled | done | done | 43 | 31 | Source census metadata complete; shared analysis pending. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | profiled | done | done | 2275 | 47 | Source census metadata complete; shared analysis pending. |
| 10 | CDC provisional county overdose counts | Complete with limitations | profiled | done | done | 9 | 30 | Source census metadata complete; shared analysis pending. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | profiled | done | done | 46 | 90 | Source census metadata complete; shared analysis pending. |
| 12 | CDC provisional overdose counts by drug class | Complete | profiled | done | done | 10 | 70 | Source census metadata complete; shared analysis pending. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | profiled | done | done | 15 | 27 | Source census metadata complete; shared analysis pending. |
| 14 | CDC opioid dispensing rates | Complete with limitations | profiled | done | done | 21 | 61 | Source census metadata complete; shared analysis pending. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | profiled | done | done | 9 | 60 | Source census metadata complete; shared analysis pending. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 40 | Source census metadata complete; shared analysis pending. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 34 | Source census metadata complete; shared analysis pending. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | profiled | done | done | 150 | 252 | Source census metadata complete; shared analysis pending. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Source census metadata complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | profiled | done | done | 237 | 2369 | Source census metadata complete; shared analysis pending. |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Source census metadata complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Source census metadata complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Source census metadata complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 97 | Source census metadata complete; shared analysis pending. |
| 28 | HRSA health center sites | Complete with limitations | profiled | done | done | 34 | 253 | Source census metadata complete; shared analysis pending. |
| 29 | CMS Provider of Services file | Complete with limitations | profiled | done | done | 991 | 1416 | Source census metadata complete; shared analysis pending. |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Source census metadata complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | profiled | done | done | 85 | 63 | Source census metadata complete; shared analysis pending. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | profiled | done | done | 79 | 81 | Source census metadata complete; shared analysis pending. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | profiled | done | done | 1147 | 168 | Source census metadata complete; shared analysis pending. |
| 36 | BEA county personal income | Complete with limitations | profiled | done | done | 220 | 226 | Source census metadata complete; shared analysis pending. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | profiled | done | done | 63 | 163 | Source census metadata complete; shared analysis pending. |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 117 | Source census metadata complete; shared analysis pending. |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 83 | Source census metadata complete; shared analysis pending. |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 183 | Source census metadata complete; shared analysis pending. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 34 | Source census metadata complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 111 | Source census metadata complete; shared analysis pending. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | profiled | done | done | 511 | 21714 | Source census metadata complete; shared analysis pending. |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 549 | Source census metadata complete; shared analysis pending. |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 87 | Source census metadata complete; shared analysis pending. |
| 46 | FBI Crime Data Explorer | Complete with limitations | profiled | done | done | 1955 | 957 | Source census metadata complete; shared analysis pending. |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Waiting for 786119680 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | profiled | done | done | 437 | 636 | Source census metadata complete; shared analysis pending. |
| 49 | USDA rural-urban continuum codes | Complete | profiled | done | done | 11 | 49 | Source census metadata complete; shared analysis pending. |
| 50 | FCC broadband data | Complete with limitations | profiled | done | done | 36 | 1722 | Source census metadata complete; shared analysis pending. |
| 51 | MIT Election Lab county presidential returns | Complete | profiled | done | done | 9 | 30 | Source census metadata complete; shared analysis pending. |
| 52 | Joint Economic Committee social capital index | Complete | profiled | done | done | 6 | 515 | Source census metadata complete; shared analysis pending. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | profiled | done | done | 10 | 62 | Source census metadata complete; shared analysis pending. |
| 54 | Census county adjacency file | Complete | profiled | done | done | 15 | 23 | Source census metadata complete; shared analysis pending. |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Source census metadata complete; shared analysis pending. |
| 56 | LEHD origin-destination files | Complete with limitations | running | done | pending | 18440 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 797 | Source census metadata complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 308 | Source census metadata complete; shared analysis pending. |
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Reusing this launch's production-file inventory |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | profiled | done | done | 27 | 48 | Source census metadata complete; shared analysis pending. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 3a44d8524a32d019f98bd977c981e70ac710e25f at 2026-12-13T13:53:17.629668+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 484786 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 609.9345.
