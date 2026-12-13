# SubstanceNet census progress

Updated (UTC): 2026-12-13T13:52:57.893742+00:00
State: **running**. Stage: **B — source metadata, sizes, types and temporal coverage**.
Snapshot: first-2025-12. Run: 20261213T134952Z-census-bc69361c.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 9/54.
Artifacts inventoried: 66605/66605.
Tables described: 2467; schemas: 83; field definitions: 624; finished stages: 1/6.
Artifact evidence: 3008/66605 applicable artifacts; products 390/21377; unfinished artifacts 63597; unfinished products 20987.
Failed: 0; blocked: 0; pending: 49; limited: 0.

Current activity: source metadata, sizes, types and temporal coverage: 6 sources active; 40 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T13:52:57.814544+00:00
Workers: 6/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7201464320 bytes; unreserved working RAM 739767808 bytes; production free 22859853824 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 40, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [55, 56, 57, 58, 59, 61, 12, 14, 15, 16, 17, 18, 21, 22, 23, 24, 26, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 48, 49, 50, 51, 52], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7201992704, 'unreserved_bytes': 739767808, 'reserved_bytes': 5439011328, 'active_reservations': 7, 'workers_resident_bytes': 318963712, 'workers_cpu_seconds': 239.58615000000003, 'memory_yields': 0, 'operations': {'overview:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 774867456, 'resident_bytes': 50454528, 'peak_resident_bytes': 50454528, 'cpu_seconds': 4.74, 'pid': 1269636, 'virtual_bytes': 60096512, 'processes': 1, 'memory_allowance_bytes': 774867456, 'elapsed_seconds': 5.107}, 'B:row-2:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 778909184, 'resident_bytes': 89272320, 'peak_resident_bytes': 89272320, 'cpu_seconds': 0.8, 'pid': 1269645, 'virtual_bytes': 99385344, 'processes': 1, 'memory_allowance_bytes': 778909184, 'elapsed_seconds': 4.74}, 'B:row-10:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 769276928, 'resident_bytes': 35844096, 'peak_residen
Measured process resources: {'process_cpu_seconds': 265.26, 'parent_cpu_seconds': 24.97, 'process_cpu_equivalents': 3.427, 'process_resident_bytes': 464060416, 'parent_resident_bytes': 77201408, 'workers_resident_bytes': 386859008, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7201992704, 'unreserved_bytes': 1582530560, 'reserved_bytes': 4664143872, 'active_reservations': 6, 'workers_resident_bytes': 386859008, 'workers_cpu_seconds': 240.29036800000003, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-02 | 2 Census county population estimates |  | checkpoint reuse | 97626/97626 files | 0s ago | 207622144 / 778909184 bytes |
| B-10 | 10 CDC provisional county overdose counts |  | source metadata, sizes, types and temporal coverage | ?/?  | 2s ago | 35844096 / 769276928 bytes |
| B-11 | 11 NCHS model-based county overdose rates |  | source metadata, sizes, types and temporal coverage | ?/?  | 2s ago | 35749888 / 769276928 bytes |
| B-12 | 53 Opportunity Insights Social Capital Atlas |  | source metadata, sizes, types and temporal coverage | ?/?  | 1s ago | 35934208 / 783528960 bytes |
| B-14 | 47 ACS 5-year county tables |  | source metadata, sizes, types and temporal coverage | ?/?  | 1s ago | 35901440 / 778234368 bytes |
| B-15 | 54 Census county adjacency file |  | source metadata, sizes, types and temporal coverage | ?/?  | 0s ago | 35807232 / 784917504 bytes |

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
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Reusing completed inventory/native evidence receipt |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Source census metadata complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Source census metadata complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | profiled | done | done | 424 | 180 | Source census metadata complete; shared analysis pending. |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 24 | Source census metadata complete; shared analysis pending. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | profiled | done | done | 9 | 30 | Source census metadata complete; shared analysis pending. |
| 8 | HIDTA county designations | Complete with limitations | profiled | done | done | 43 | 31 | Source census metadata complete; shared analysis pending. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | profiled | done | done | 2275 | 47 | Source census metadata complete; shared analysis pending. |
| 10 | CDC provisional county overdose counts | Complete with limitations | running | done | pending | 9 | 0 | Waiting for 769481216 working bytes; completed evidence stays on disk. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | running | done | pending | 46 | 0 | Waiting for 769481216 working bytes; completed evidence stays on disk. |
| 12 | CDC provisional overdose counts by drug class | Complete | inventoried | done | pending | 10 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | profiled | done | done | 15 | 27 | Source census metadata complete; shared analysis pending. |
| 14 | CDC opioid dispensing rates | Complete with limitations | inventoried | done | pending | 21 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | inventoried | done | pending | 9 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | inventoried | done | pending | 150 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | inventoried | done | pending | 50 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | inventoried | done | pending | 237 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 23 | CBP nationwide drug seizures | Complete | inventoried | done | pending | 19 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 24 | CDC AtlasPlus | Complete with limitations | inventoried | done | pending | 25 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 26 | CMS NPPES provider registry | Excluded from first version | inventoried | done | pending | 266 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 27 | HRSA shortage area designations | Complete with limitations | inventoried | done | pending | 101 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 28 | HRSA health center sites | Complete with limitations | inventoried | done | pending | 34 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 29 | CMS Provider of Services file | Complete with limitations | inventoried | done | pending | 991 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 32 | CDC PLACES | Complete | inventoried | done | pending | 30 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | inventoried | done | pending | 85 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | inventoried | done | pending | 79 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | inventoried | done | pending | 1147 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | inventoried | done | pending | 220 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | inventoried | done | pending | 63 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | inventoried | done | pending | 148 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | inventoried | done | pending | 10 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | inventoried | done | pending | 361 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | inventoried | done | pending | 6 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 42 | Census Building Permits Survey | Complete with limitations | inventoried | done | pending | 40 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | inventoried | done | pending | 511 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | inventoried | done | pending | 7007 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | inventoried | done | pending | 40 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | inventoried | done | pending | 1955 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Waiting for 786119680 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | running | done | pending | 10 | 0 | Waiting for 769481216 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | running | done | pending | 15 | 0 | Waiting for 762203136 working bytes; completed evidence stays on disk. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | inventoried | done | pending | 18440 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 4714c851296c6972c583949054f0569b40f9f3d6 at 2026-12-13T13:51:57.343790+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 609.9345.
