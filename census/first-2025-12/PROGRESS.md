# SubstanceNet census progress

Updated (UTC): 2026-12-13T13:53:14.269288+00:00
State: **running**. Stage: **B — source metadata, sizes, types and temporal coverage**.
Snapshot: first-2025-12. Run: 20261213T134952Z-census-bc69361c.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 41/54.
Artifacts inventoried: 66605/66605.
Tables described: 49432; schemas: 1044; field definitions: 28048; finished stages: 1/6.
Artifact evidence: 9480/66605 applicable artifacts; products 2106/21364; unfinished artifacts 57125; unfinished products 19258.
Failed: 0; blocked: 0; pending: 47; limited: 0.

Current activity: source metadata, sizes, types and temporal coverage: 8 sources active; 5 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T13:53:13.743664+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7316758528 bytes; unreserved working RAM 828143616 bytes; production free 22440464384 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 5, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [48, 49, 50, 51, 52], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7348371456, 'unreserved_bytes': 54182912, 'reserved_bytes': 6281432064, 'active_reservations': 8, 'workers_resident_bytes': 329420800, 'workers_cpu_seconds': 280.1967479999999, 'memory_yields': 0, 'operations': {'B:row-47:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 778234368, 'resident_bytes': 35905536, 'peak_resident_bytes': 35905536, 'cpu_seconds': 3.38, 'pid': 1269677, 'virtual_bytes': 44851200, 'processes': 1, 'memory_allowance_bytes': 778234368, 'elapsed_seconds': 17.273}, 'B:row-56:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 763700736, 'resident_bytes': 35848192, 'peak_resident_bytes': 35848192, 'cpu_seconds': 9.66, 'pid': 1269707, 'virtual_bytes': 44982272, 'processes': 1, 'memory_allowance_bytes': 763700736, 'elapsed_seconds': 15.846}, 'B:row-59:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 791283712, 'resident_bytes': 35794944, 'peak_resident_bytes': 35794944, 'cpu_seconds': 2.92, 'pid': 1269798, 'virtual_bytes': 44847104, 'processes': 1, 'memory_allowance_bytes': 791283712, '
Measured process resources: {'process_cpu_seconds': 313.017, 'parent_cpu_seconds': 32.76, 'process_cpu_equivalents': 3.03, 'process_resident_bytes': 435757056, 'parent_resident_bytes': 78278656, 'workers_resident_bytes': 357478400, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7296880640, 'unreserved_bytes': 30749696, 'reserved_bytes': 6281432064, 'active_reservations': 8, 'workers_resident_bytes': 357478400, 'workers_cpu_seconds': 280.2567479999999, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-14 | 47 ACS 5-year county tables |  | source metadata, sizes, types and temporal coverage | ?/?  | 17s ago | 35905536 / 778234368 bytes |
| B-17 | 56 LEHD origin-destination files |  | source metadata, sizes, types and temporal coverage | ?/?  | 16s ago | 35848192 / 763700736 bytes |
| B-20 | 59 FHWA National Highway System |  | source metadata, sizes, types and temporal coverage | ?/?  | 15s ago | 35794944 / 791283712 bytes |
| B-46 | 42 Census Building Permits Survey |  | source metadata, sizes, types and temporal coverage | ?/?  | 2s ago | 114274304 / 784772608 bytes |
| B-47 | 43 HUD Comprehensive Housing Affordability Strategy |  | source metadata, sizes, types and temporal coverage | ?/?  | 1s ago | 35901440 / 783075840 bytes |
| B-48 | 44 HUD Point-in-Time counts |  | source metadata, sizes, types and temporal coverage | ?/?  | 1s ago | 35794944 / 789574656 bytes |
| B-49 | 45 Eviction Lab |  | source metadata, sizes, types and temporal coverage | ?/?  | 0s ago | 35901440 / 798838272 bytes |
| B-50 | 46 FBI Crime Data Explorer |  | source metadata, sizes, types and temporal coverage | ?/?  | 0s ago | 28057600 / 791951872 bytes |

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
| 42 | Census Building Permits Survey | Complete with limitations | running | done | pending | 40 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | running | done | pending | 511 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | running | done | pending | 7007 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | running | done | pending | 40 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | running | done | pending | 1955 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Waiting for 786119680 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Waiting for 767009792 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | profiled | done | done | 10 | 62 | Source census metadata complete; shared analysis pending. |
| 54 | Census county adjacency file | Complete | profiled | done | done | 15 | 23 | Source census metadata complete; shared analysis pending. |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Source census metadata complete; shared analysis pending. |
| 56 | LEHD origin-destination files | Complete with limitations | running | done | pending | 18440 | 0 | Waiting for 772347392 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 797 | Source census metadata complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 308 | Source census metadata complete; shared analysis pending. |
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Waiting for 763700736 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | profiled | done | done | 27 | 48 | Source census metadata complete; shared analysis pending. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 70c51bbd3c8b917ae5519239dfd7bf3e39dd9fab at 2026-12-13T13:53:09.020566+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 484786 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 609.9345.
