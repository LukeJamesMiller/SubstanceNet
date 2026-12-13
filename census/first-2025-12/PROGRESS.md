# SubstanceNet census progress

Updated (UTC): 2026-12-13T02:05:39.692470+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T020306Z-census-4a16f176.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 13/54.
Artifacts inventoried: 66605/66605.
Tables described: 1955; schemas: 107; field definitions: 742; finished stages: 1/6.
Artifact evidence: 2869/66605 applicable artifacts; products 339/21377; unfinished artifacts 63736; unfinished products 21038.
Failed: 0; blocked: 0; pending: 47; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 34 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T02:05:39.351247+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 6932406272 bytes; unreserved working RAM 1411367936 bytes; production free 89009819648 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 34, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [24, 26, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7047639040, 'unreserved_bytes': 9403904, 'reserved_bytes': 6229213696, 'active_reservations': 8, 'workers_resident_bytes': 533155840, 'workers_cpu_seconds': 221.006708, 'memory_yields': 0, 'operations': {'B:row-2:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 777939456, 'resident_bytes': 164503552, 'peak_resident_bytes': 164503552, 'cpu_seconds': 4.75, 'pid': 979940, 'virtual_bytes': 176345088, 'processes': 1, 'memory_allowance_bytes': 777939456, 'elapsed_seconds': 6.811}, 'B:row-5:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 777939456, 'resident_bytes': 162779136, 'peak_resident_bytes': 193646592, 'cpu_seconds': 3.99, 'pid': 979944, 'virtual_bytes': 172744704, 'processes': 1, 'memory_allowance_bytes': 777939456, 'elapsed_seconds': 6.747}, 'B:row-13:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 793358336, 'resident_bytes': 101662720, 'peak_resident_bytes': 101662720, 'cpu_se
Measured process resources: {'process_cpu_seconds': 241.647, 'parent_cpu_seconds': 19.64, 'process_cpu_equivalents': 3.636, 'process_resident_bytes': 770682880, 'parent_resident_bytes': 71467008, 'workers_resident_bytes': 699215872, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7000313856, 'unreserved_bytes': 128138752, 'reserved_bytes': 6229213696, 'active_reservations': 8, 'workers_resident_bytes': 699215872, 'workers_cpu_seconds': 222.006708, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-02 | 2 Census county population estimates | CC-EST2020-AGESEX-11.csv.sidecar.json | native profile | 25/1352 assets | 0s ago | 164511744 / 777939456 bytes |
| B-05 | 5 HUD Continuum of Care boundary files | cart-2018-offset-0240.csv.gz | native profile | 147/424 assets | 0s ago | 162934784 / 777939456 bytes |
| B-13 | 13 NCHS provisional COVID-19 deaths by county |  | native tables, fields and coverage | ?/?  | 3s ago | 211660800 / 793358336 bytes |
| B-15 | 15 CDC buprenorphine and naloxone dispensing rates |  | native tables, fields and coverage | ?/?  | 2s ago | 34902016 / 789412352 bytes |
| B-18 | 18 CMS Medicare Part D prescribers |  | native tables, fields and coverage | ?/?  | 1s ago | 34742272 / 763665920 bytes |
| B-19 | 21 DEA NFLIS-Drug public data |  | native tables, fields and coverage | ?/?  | 0s ago | 35045376 / 767243776 bytes |
| B-20 | 22 DEA ARCOS retail drug summary reports |  | native tables, fields and coverage | ?/?  | 0s ago | 32530432 / 779827200 bytes |
| B-21 | 23 CBP nationwide drug seizures |  | native tables, fields and coverage | ?/?  | 0s ago | 22888448 / 779827200 bytes |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

## Live owner controls

Requested revision: e0f13735d7debea2ab2102955b2b83c04f7ff4c1cb29870a8c09cbff5b4f1c40.
Applied revision: e0f13735d7debea2ab2102955b2b83c04f7ff4c1cb29870a8c09cbff5b4f1c40.
Open questions: Q-046.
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
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: native evidence complete for 25/1,352 assets; examined 25 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Native evidence complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Native evidence complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | running | done | pending | 424 | 0 | Row 5: native evidence complete for 147/424 assets; examined 150 |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 24 | Native evidence complete; shared analysis pending. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 8 | HIDTA county designations | Complete with limitations | profiled | done | done | 43 | 31 | Native evidence complete; shared analysis pending. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | profiled | done | done | 2275 | 47 | Native evidence complete; shared analysis pending. |
| 10 | CDC provisional county overdose counts | Complete with limitations | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | profiled | done | done | 46 | 90 | Native evidence complete; shared analysis pending. |
| 12 | CDC provisional overdose counts by drug class | Complete | profiled | done | done | 10 | 70 | Native evidence complete; shared analysis pending. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | running | done | pending | 15 | 0 | Waiting for 769630720 working bytes; completed evidence stays on disk. |
| 14 | CDC opioid dispensing rates | Complete with limitations | profiled | done | done | 21 | 61 | Native evidence complete; shared analysis pending. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | running | done | pending | 9 | 0 | Waiting for 769630720 working bytes; completed evidence stays on disk. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 40 | Native evidence complete; shared analysis pending. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 34 | Native evidence complete; shared analysis pending. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Waiting for 748441600 working bytes; completed evidence stays on disk. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | running | done | pending | 50 | 0 | Waiting for 763665920 working bytes; completed evidence stays on disk. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | running | done | pending | 237 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 23 | CBP nationwide drug seizures | Complete | running | done | pending | 19 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 24 | CDC AtlasPlus | Complete with limitations | inventoried | done | pending | 25 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 26 | CMS NPPES provider registry | Excluded from first version | inventoried | done | pending | 266 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 27 | HRSA shortage area designations | Complete with limitations | inventoried | done | pending | 101 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 28 | HRSA health center sites | Complete with limitations | inventoried | done | pending | 34 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 29 | CMS Provider of Services file | Complete with limitations | inventoried | done | pending | 991 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 32 | CDC PLACES | Complete | inventoried | done | pending | 30 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | inventoried | done | pending | 85 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | inventoried | done | pending | 79 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | inventoried | done | pending | 1147 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | inventoried | done | pending | 220 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | inventoried | done | pending | 63 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | inventoried | done | pending | 148 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | inventoried | done | pending | 10 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | inventoried | done | pending | 361 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | inventoried | done | pending | 6 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 42 | Census Building Permits Survey | Complete with limitations | inventoried | done | pending | 40 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | inventoried | done | pending | 511 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | inventoried | done | pending | 7007 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | inventoried | done | pending | 40 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | inventoried | done | pending | 1955 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | inventoried | done | pending | 21675 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | inventoried | done | pending | 18440 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Waiting for 767243776 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 0f1dbbc1b0e251e248536f0a1f6eb773865d31b5 at 2026-12-13T02:05:34.569420+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.6787.
