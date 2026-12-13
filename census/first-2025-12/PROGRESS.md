# SubstanceNet census progress

Updated (UTC): 2026-12-13T01:54:16.920698+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T015332Z-census-a29a007b.

Sources fully assessed: **0/55**. Inventoried: 18/55. Data-bearing sources profiled: 0/54.
Artifacts inventoried: 4636; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Artifact evidence: 0/4636 applicable artifacts; products 0/934; unfinished artifacts 4636; unfinished products 934.
Failed: 0; blocked: 0; pending: 47; limited: 0.

Current activity: acquisition inventory: 8 sources active; 29 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T01:54:16.887216+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7156043776 bytes; unreserved working RAM 655745536 bytes; production free 91301355520 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 29, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [58, 59, 61, 26, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7454162944, 'unreserved_bytes': 204817920, 'reserved_bytes': 6215993856, 'active_reservations': 8, 'workers_resident_bytes': 308826112, 'workers_cpu_seconds': 33.58762299999999, 'memory_yields': 0, 'operations': {'A:row-11:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 785867776, 'resident_bytes': 99397632, 'peak_resident_bytes': 99397632, 'cpu_seconds': 0.25, 'pid': 971817, 'virtual_bytes': 109314048, 'processes': 1, 'memory_allowance_bytes': 785867776, 'elapsed_seconds': 5.27}, 'A:row-13:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 766857216, 'resident_bytes': 34746368, 'peak_resident_bytes': 34746368, 'cpu_seconds': 0.11, 'pid': 971826, 'virtual_bytes': 44167168, 'processes': 1, 'memory_allowance_bytes': 766857216, 'elapsed_seconds': 4.698}, 'A:row-15:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 765336064, 'resident_bytes': 34918400, 'peak_resident_bytes': 34918400, 'cpu_seconds': 0.1, 'pid
Measured process resources: {'process_cpu_seconds': 40.078, 'parent_cpu_seconds': 5.81, 'process_cpu_equivalents': 1.607, 'process_resident_bytes': 509071360, 'parent_resident_bytes': 53809152, 'workers_resident_bytes': 455262208, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7376592896, 'unreserved_bytes': 273683968, 'reserved_bytes': 6215993856, 'active_reservations': 8, 'workers_resident_bytes': 455262208, 'workers_cpu_seconds': 34.267622999999986, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-11 | 11 NCHS model-based county overdose rates |  | checkpoint reuse | 97626/97626 files | 0s ago | 209715200 / 785867776 bytes |
| A-13 | 13 NCHS provisional COVID-19 deaths by county |  | acquisition inventory | ?/?  | 5s ago | 34746368 / 766857216 bytes |
| A-15 | 15 CDC buprenorphine and naloxone dispensing rates |  | acquisition inventory | ?/?  | 4s ago | 34918400 / 765336064 bytes |
| A-19 | 21 DEA NFLIS-Drug public data |  | acquisition inventory | ?/?  | 2s ago | 35102720 / 755659264 bytes |
| A-20 | 22 DEA ARCOS retail drug summary reports | report_yr_2016.pdf | inventory | 1/? assets | 2s ago | 34779136 / 759088128 bytes |
| A-24 | 55 ACS county-to-county commuting flows |  | acquisition inventory | ?/?  | 0s ago | 35110912 / 790291968 bytes |
| A-25 | 56 LEHD origin-destination files |  | acquisition inventory | ?/?  | 0s ago | 36212736 / 790291968 bytes |
| A-26 | 57 IRS county-to-county migration |  | acquisition inventory | ?/?  | 0s ago | 34676736 / 802601472 bytes |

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
| 11 | NCHS model-based county overdose rates | Complete with limitations | running | pending | pending | 0 | 0 | Reusing completed inventory/native evidence receipt |
| 12 | CDC provisional overdose counts by drug class | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | running | pending | pending | 0 | 0 | Waiting for 785867776 working bytes; completed evidence stays on disk. |
| 14 | CDC opioid dispensing rates | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 766017024 working bytes; completed evidence stays on disk. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | inventoried | done | pending | 150 | 0 | Inventory complete. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 766905856 working bytes; completed evidence stays on disk. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | running | pending | pending | 0 | 0 | Row 22: inventory 1 registered objects |
| 23 | CBP nationwide drug seizures | Complete | inventoried | done | pending | 19 | 0 | Inventory complete. |
| 24 | CDC AtlasPlus | Complete with limitations | inventoried | done | pending | 25 | 0 | Inventory complete. |
| 26 | CMS NPPES provider registry | Excluded from first version | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 27 | HRSA shortage area designations | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 28 | HRSA health center sites | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 29 | CMS Provider of Services file | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 32 | CDC PLACES | Complete | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 42 | Census Building Permits Survey | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 49 | USDA rural-urban continuum codes | Complete | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 51 | MIT Election Lab county presidential returns | Complete | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 52 | Joint Economic Committee social capital index | Complete | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 55 | ACS county-to-county commuting flows | Complete | running | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 754124288 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: c5f608240ee22f4d813177eed3b9b14830962ca0 at 2026-12-13T01:54:11.748413+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.6787.
