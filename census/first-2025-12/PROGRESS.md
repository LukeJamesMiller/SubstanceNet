# SubstanceNet census progress

Updated (UTC): 2026-12-13T13:50:01.876137+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T134952Z-census-bc69361c.

Sources fully assessed: **0/55**. Inventoried: 0/55. Data-bearing sources profiled: 0/54.
Artifacts inventoried: 0; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Artifact evidence: 0/0 applicable artifacts; products 0/0; unfinished artifacts 0; unfinished products 0.
Failed: 0; blocked: 0; pending: 47; limited: 0.

Current activity: acquisition inventory: 8 sources active; 47 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T13:50:00.014917+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7510646784 bytes; unreserved working RAM 111152128 bytes; production free 23032156160 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 47, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21, 22, 23, 24, 26, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7515033600, 'unreserved_bytes': 120462336, 'reserved_bytes': 6348968960, 'active_reservations': 8, 'workers_resident_bytes': 296574976, 'workers_cpu_seconds': 5.259444, 'memory_yields': 0, 'operations': {'A:row-1:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 792275456, 'resident_bytes': 35856384, 'peak_resident_bytes': 35856384, 'cpu_seconds': 0.15, 'pid': 1267205, 'virtual_bytes': 44982272, 'processes': 1, 'memory_allowance_bytes': 792275456, 'elapsed_seconds': 7.375}, 'A:row-2:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 792275456, 'resident_bytes': 35905536, 'peak_resident_bytes': 35905536, 'cpu_seconds': 0.56, 'pid': 1267207, 'virtual_bytes': 44847104, 'processes': 1, 'memory_allowance_bytes': 792275456, 'elapsed_seconds': 7.107}, 'A:row-3:8ff5f8fbb99b6ea85d5ca1521536ebb26f588ec52c2312abc945a9275c2095ab': {'allowance_bytes': 792275456, 'resident_bytes': 357826
Measured process resources: {'process_cpu_seconds': 6.699, 'parent_cpu_seconds': 1.44, 'process_cpu_equivalents': 0.635, 'process_resident_bytes': 343220224, 'parent_resident_bytes': 46645248, 'workers_resident_bytes': 296574976, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7514968064, 'unreserved_bytes': 120396800, 'reserved_bytes': 6348968960, 'active_reservations': 8, 'workers_resident_bytes': 296574976, 'workers_cpu_seconds': 5.259444, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-01 | 1 Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk |  | inventory | ?/?  | 2s ago | 35856384 / 792275456 bytes |
| A-02 | 2 Census county population estimates |  | inventory | ?/?  | 1s ago | 35905536 / 792275456 bytes |
| A-03 | 3 OMB metropolitan and micropolitan delineation files |  | inventory | ?/?  | 2s ago | 35782656 / 792275456 bytes |
| A-04 | 4 HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files |  | inventory | ?/?  | 2s ago | 35815424 / 792275456 bytes |
| A-05 | 5 HUD Continuum of Care boundary files |  | inventory | ?/?  | 2s ago | 35852288 / 792275456 bytes |
| A-06 | 6 Census Gazetteer county file |  | inventory | ?/?  | 2s ago | 35782656 / 792275456 bytes |
| A-07 | 7 NCHS Urban-Rural Classification Scheme for Counties |  | inventory | 11996/? files | 2s ago | 45785088 / 792275456 bytes |
| A-08 | 8 HIDTA county designations |  | acquisition inventory | ?/?  | 4s ago | 35794944 / 803040768 bytes |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

## Live owner controls

Requested revision: 01c5b5e9e7d01d9b9c1ca80a3738f07164283b1708b6c0c5f19c9cc82687678b.
Applied revision: 01c5b5e9e7d01d9b9c1ca80a3738f07164283b1708b6c0c5f19c9cc82687678b.
Open questions: Q-050.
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
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 2 | Census county population estimates | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 6 | Census Gazetteer county file | Complete | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | running | pending | pending | 0 | 0 | Inventoried 11,996 production filesystem entries |
| 8 | HIDTA county designations | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 10 | CDC provisional county overdose counts | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 12 | CDC provisional overdose counts by drug class | Complete | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 14 | CDC opioid dispensing rates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 23 | CBP nationwide drug seizures | Complete | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 24 | CDC AtlasPlus | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 26 | CMS NPPES provider registry | Excluded from first version | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 27 | HRSA shortage area designations | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 28 | HRSA health center sites | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 29 | CMS Provider of Services file | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 32 | CDC PLACES | Complete | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 42 | Census Building Permits Survey | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800227840 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 55 | ACS county-to-county commuting flows | Complete | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 800513536 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: c10177fda0a400517ed336e2976a27da7bce4235 at 2026-12-13T13:49:56.753919+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 609.9345.
