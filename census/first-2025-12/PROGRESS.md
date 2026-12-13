# SubstanceNet census progress

Updated (UTC): 2026-12-13T15:46:04.227788+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T154522Z-census-93f7966d.

Data-bearing source metadata complete: **0/54**. Inventoried: 34/55. Final analysis assessed: 0/55.
Artifacts inventoried: 15864; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Artifact evidence: 0/15864 applicable artifacts; products 0/2126; unfinished artifacts 15864; unfinished products 2126.
Metadata unfinished: 54; completed metadata awaiting final analysis: 0. Failed: 0; blocked: 0; limited: 0.

Current activity: acquisition inventory: 7 sources active; 14 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T15:46:03.923726+00:00
Workers: 7/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7208660992 bytes; unreserved working RAM 673225216 bytes; production free 19602948096 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 14, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [21, 22, 23, 24, 26, 36, 37, 38, 39, 40, 45, 46, 47, 56], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7338401792, 'unreserved_bytes': 737297408, 'reserved_bytes': 5497142272, 'active_reservations': 7, 'workers_resident_bytes': 238215168, 'workers_cpu_seconds': 49.48237900000001, 'memory_yields': 10, 'operations': {'A:row-59': {'allowance_bytes': 779277312, 'resident_bytes': 36151296, 'peak_resident_bytes': 36151296, 'cpu_seconds': 2.59, 'pid': 1325581, 'virtual_bytes': 45219840, 'processes': 1, 'address_space_remaining_bytes': 743838720, 'memory_maximum_bytes': 6932090880, 'memory_allowance_bytes': 779277312, 'elapsed_seconds': 2.607}, 'A:row-61': {'allowance_bytes': 793971712, 'resident_bytes': 36028416, 'peak_resident_bytes': 36028416, 'cpu_seconds': 0.16, 'pid': 1325588, 'virtual_bytes': 45219840, 'processes': 1, 'address_space_remaining_bytes': 758590464, 'memory_maximum_bytes': 6929969152, 'memory_allowance_bytes': 793971712, 'elapsed_seconds': 2.055}, 'A:row-10': {'allowance_bytes': 793971712, 'resident_bytes': 36130816, 'peak_resident_bytes': 36130816, 'cpu_seconds': 0.14, 'pid': 1325590, 'virtual_bytes': 45219840, 'processes': 1, 'address_space_remaining_bytes': 758
Measured process resources: {'process_cpu_seconds': 60.642, 'parent_cpu_seconds': 10.62, 'process_cpu_equivalents': 3.348, 'process_resident_bytes': 397774848, 'parent_resident_bytes': 57098240, 'workers_resident_bytes': 340676608, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7338401792, 'unreserved_bytes': 839758848, 'reserved_bytes': 5497142272, 'active_reservations': 7, 'workers_resident_bytes': 340676608, 'workers_cpu_seconds': 50.02237900000001, 'memory_yields': 10}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-35 | 59 FHWA National Highway System |  | acquisition inventory | ?/?  | 2s ago | 36151296 / 779277312 bytes |
| A-36 | 61 NOAA county climate series (nClimDiv) |  | acquisition inventory | ?/?  | 2s ago | 36028416 / 793971712 bytes |
| A-37 | 10 CDC provisional county overdose counts |  | acquisition inventory | ?/?  | 2s ago | 138592256 / 793971712 bytes |
| A-38 | 11 NCHS model-based county overdose rates |  | acquisition inventory | ?/?  | 1s ago | 36073472 / 787372032 bytes |
| A-39 | 16 CMS Medicare Part D opioid prescribing rates by geography |  | acquisition inventory | ?/?  | 1s ago | 36081664 / 771576832 bytes |
| A-40 | 17 CMS Medicaid opioid prescribing rates by geography |  | acquisition inventory | ?/?  | 0s ago | 36081664 / 786460160 bytes |
| A-41 | 18 CMS Medicare Part D prescribers |  | acquisition inventory | ?/?  | 0s ago | 21667840 / 784512512 bytes |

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
| 10 | CDC provisional county overdose counts | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 779277312 working bytes; completed evidence stays on disk. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 777648640 working bytes; completed evidence stays on disk. |
| 12 | CDC provisional overdose counts by drug class | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 14 | CDC opioid dispensing rates | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 777648640 working bytes; completed evidence stays on disk. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 777648640 working bytes; completed evidence stays on disk. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 777648640 working bytes; completed evidence stays on disk. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 23 | CBP nationwide drug seizures | Complete | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 24 | CDC AtlasPlus | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 26 | CMS NPPES provider registry | Excluded from first version | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 27 | HRSA shortage area designations | Complete with limitations | inventoried | done | pending | 101 | 0 | Inventory complete. |
| 28 | HRSA health center sites | Complete with limitations | inventoried | done | pending | 34 | 0 | Inventory complete. |
| 29 | CMS Provider of Services file | Complete with limitations | inventoried | done | pending | 991 | 0 | Inventory complete. |
| 32 | CDC PLACES | Complete | inventoried | done | pending | 30 | 0 | Inventory complete. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | inventoried | done | pending | 85 | 0 | Inventory complete. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | inventoried | done | pending | 79 | 0 | Inventory complete. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | inventoried | done | pending | 1147 | 0 | Inventory complete. |
| 36 | BEA county personal income | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 42 | Census Building Permits Survey | Complete with limitations | inventoried | done | pending | 40 | 0 | Inventory complete. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | inventoried | done | pending | 511 | 0 | Inventory complete. |
| 44 | HUD Point-in-Time counts | Complete with limitations | inventoried | done | pending | 7007 | 0 | Inventory complete. |
| 45 | Eviction Lab | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Inventory complete. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Inventory complete. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Inventory complete. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Inventory complete. |
| 56 | LEHD origin-destination files | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 779304960 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Inventory complete. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Inventory complete. |
| 59 | FHWA National Highway System | Complete | running | pending | pending | 0 | 0 | Waiting for 781414400 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 779277312 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 0f70428a560d2262e99626844e8c41b2e6208f20 at 2026-12-13T15:45:59.099541+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 612.8252.
