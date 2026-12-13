# SubstanceNet census progress

Updated (UTC): 2026-12-13T15:45:56.835718+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T154522Z-census-93f7966d.

Data-bearing source metadata complete: **0/54**. Inventoried: 18/55. Final analysis assessed: 0/55.
Artifacts inventoried: 4909; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Artifact evidence: 0/4909 applicable artifacts; products 0/974; unfinished artifacts 4909; unfinished products 974.
Metadata unfinished: 54; completed metadata awaiting final analysis: 0. Failed: 0; blocked: 0; limited: 0.

Current activity: acquisition inventory: 8 sources active; 29 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/unlimited; model calls 0/unlimited. Owner controls applied to the running repair supervisor; unfinished work will be reconsidered.
Last useful progress (UTC): 2026-12-13T15:45:56.462543+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7374684160 bytes; unreserved working RAM 1542233088 bytes; production free 19603341312 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 29, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 45, 46, 47, 56, 57, 58, 59, 61, 10, 11, 16, 17, 18, 21, 22, 23, 24, 26], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7400108032, 'unreserved_bytes': 75758592, 'reserved_bytes': 6309315584, 'active_reservations': 8, 'workers_resident_bytes': 327143424, 'workers_cpu_seconds': 32.503862, 'memory_yields': 10, 'operations': {'A:row-3': {'allowance_bytes': 795001344, 'resident_bytes': 36106240, 'peak_resident_bytes': 36106240, 'cpu_seconds': 0.19, 'pid': 1324792, 'virtual_bytes': 45219840, 'processes': 1, 'memory_allowance_bytes': 795001344, 'elapsed_seconds': 32.412, 'address_space_remaining_bytes': 759599616, 'memory_maximum_bytes': 6934650880}, 'A:row-49': {'allowance_bytes': 798468096, 'resident_bytes': 36089856, 'peak_resident_bytes': 36089856, 'cpu_seconds': 0.12, 'pid': 1325364, 'virtual_bytes': 45219840, 'processes': 1, 'address_space_remaining_bytes': 763070464, 'memory_maximum_bytes': 6931456000, 'memory_allowance_bytes': 798468096, 'elapsed_seconds': 3.445}, 'A:row-53': {'allowance_bytes': 773105152, 'resident_bytes': 36057088, 'peak_resident_bytes': 36057088, 'cpu_seconds': 0.11, 'pid': 1325376, 'virtual_bytes': 45219840, '
Measured process resources: {'process_cpu_seconds': 39.204, 'parent_cpu_seconds': 6.63, 'process_cpu_equivalents': 1.965, 'process_resident_bytes': 423567360, 'parent_resident_bytes': 53399552, 'workers_resident_bytes': 370167808, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7400108032, 'unreserved_bytes': 118782976, 'reserved_bytes': 6309315584, 'active_reservations': 8, 'workers_resident_bytes': 370167808, 'workers_cpu_seconds': 32.573862, 'memory_yields': 10}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-03 | 3 OMB metropolitan and micropolitan delineation files |  | inventory | ?/?  | 27s ago | 36106240 / 795001344 bytes |
| A-15 | 49 USDA rural-urban continuum codes |  | acquisition inventory | ?/?  | 3s ago | 36089856 / 798468096 bytes |
| A-19 | 53 Opportunity Insights Social Capital Atlas |  | acquisition inventory | ?/?  | 2s ago | 36057088 / 773105152 bytes |
| A-21 | 55 ACS county-to-county commuting flows |  | acquisition inventory | ?/?  | 1s ago | 146739200 / 782150144 bytes |
| A-22 | 41 FHFA House Price Index |  | acquisition inventory | ?/?  | 1s ago | 36098048 / 800108032 bytes |
| A-24 | 43 HUD Comprehensive Housing Affordability Strategy |  | acquisition inventory | ?/?  | 0s ago | 36052992 / 778029056 bytes |
| A-25 | 44 HUD Point-in-Time counts |  | acquisition inventory | ?/?  | 0s ago | 21508096 / 784319488 bytes |
| A-26 | 27 HRSA shortage area designations |  | acquisition inventory | ?/?  | 0s ago | 21516288 / 798134272 bytes |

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
| 3 | OMB metropolitan and micropolitan delineation files | Complete | running | pending | pending | 0 | 0 | Waiting for this launch's shared production inventory |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | inventoried | done | pending | 118 | 0 | Inventory complete. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | inventoried | done | pending | 424 | 0 | Inventory complete. |
| 6 | Census Gazetteer county file | Complete | inventoried | done | pending | 24 | 0 | Inventory complete. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 8 | HIDTA county designations | Complete with limitations | inventoried | done | pending | 43 | 0 | Inventory complete. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | inventoried | done | pending | 2275 | 0 | Inventory complete. |
| 10 | CDC provisional county overdose counts | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 12 | CDC provisional overdose counts by drug class | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 14 | CDC opioid dispensing rates | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 23 | CBP nationwide drug seizures | Complete | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 24 | CDC AtlasPlus | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 26 | CMS NPPES provider registry | Excluded from first version | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 27 | HRSA shortage area designations | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 28 | HRSA health center sites | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 29 | CMS Provider of Services file | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 32 | CDC PLACES | Complete | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 36 | BEA county personal income | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 38 | Census County Business Patterns | Complete | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 39 | Census SNAP recipient estimates | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 40 | HUD Fair Market Rents | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 41 | FHFA House Price Index | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 767098880 working bytes; completed evidence stays on disk. |
| 42 | Census Building Permits Survey | Complete with limitations | inventoried | done | pending | 40 | 0 | Inventory complete. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 766236672 working bytes; completed evidence stays on disk. |
| 44 | HUD Point-in-Time counts | Complete with limitations | running | pending | pending | 0 | 0 | Waiting for 778029056 working bytes; completed evidence stays on disk. |
| 45 | Eviction Lab | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 46 | FBI Crime Data Explorer | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 47 | ACS 5-year county tables | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Inventory complete. |
| 49 | USDA rural-urban continuum codes | Complete | running | pending | pending | 0 | 0 | Waiting for 790437888 working bytes; completed evidence stays on disk. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Inventory complete. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | running | pending | pending | 0 | 0 | Waiting for 787044352 working bytes; completed evidence stays on disk. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 55 | ACS county-to-county commuting flows | Complete | running | pending | pending | 0 | 0 | Waiting for 767098880 working bytes; completed evidence stays on disk. |
| 56 | LEHD origin-destination files | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 57 | IRS county-to-county migration | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 58 | ACS county-to-county migration flows | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 59 | FHWA National Highway System | Complete | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | pending | pending | pending | 0 | 0 | Waiting for 784319488 working bytes; completed evidence stays on disk. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 166c4be4a1b61aefacb589908f4e442816a9e658 at 2026-12-13T15:45:51.733653+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 612.8252.
