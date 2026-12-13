# SubstanceNet census progress

Updated (UTC): 2026-12-13T07:02:51.036969+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T020306Z-census-4a16f176.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 51/54.
Artifacts inventoried: 66605/66605.
Tables described: 101110; schemas: 3091; field definitions: 54254; finished stages: 1/6.
Artifact evidence: 45967/66605 applicable artifacts; products 3875/21363; unfinished artifacts 20638; unfinished products 17488.
Failed: 0; blocked: 0; pending: 52; limited: 0.

Current activity: native tables, fields and coverage: 3 sources active; 0 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **resolved**; packets 31/unlimited; model calls 468/unlimited. Stage B correction targets: 1/1 sources complete; 1 actually retried, 0 completed before retry.
Last useful progress (UTC): 2026-12-13T07:02:49.678374+00:00
Workers: 3/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7171289088 bytes; unreserved working RAM 4036129792 bytes; production free 19739881472 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7171801088, 'unreserved_bytes': 4036826112, 'reserved_bytes': 2341014528, 'active_reservations': 3, 'workers_resident_bytes': 548216832, 'workers_cpu_seconds': 65083.96782800001, 'memory_yields': 0, 'operations': {'B:row-18:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 763665920, 'resident_bytes': 162742272, 'peak_resident_bytes': 162742272, 'cpu_seconds': 16480.78, 'pid': 980091, 'virtual_bytes': 174690304, 'processes': 1, 'memory_allowance_bytes': 763665920, 'elapsed_seconds': 17831.9}, 'B:row-47:08efd2b95780b983787e4f9eee285b28cf64f59541f6ad2c92db9d21ae9f61c8': {'allowance_bytes': 784407552, 'resident_bytes': 180457472, 'peak_resident_bytes': 180457472, 'cpu_seconds': 15187.95, 'pid': 994269, 'virtual_bytes': 191668224, 'processes': 1, 'memory_allowance_bytes': 784407552, 'elapsed_seconds': 16667.421}, 'B:row-59:3dbbf9cf9a471298b40420108d0eb99ea20c04704efb832b4e233553ea97c812': {'allowance_bytes': 792941056, 'resident_bytes': 205017088, 'peak_resident_bytes': 205017088, 'cpu_seconds': 10037.34, 'pid': 1051036, 'virtual_bytes': 216592384, 'processes': 1, 'memory_allowance_bytes': 79294
Measured process resources: {'process_cpu_seconds': 66212.868, 'parent_cpu_seconds': 1127.15, 'process_cpu_equivalents': 2.988, 'process_resident_bytes': 686030848, 'parent_resident_bytes': 137814016, 'workers_resident_bytes': 548216832, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7172878336, 'unreserved_bytes': 4037903360, 'reserved_bytes': 2341014528, 'active_reservations': 3, 'workers_resident_bytes': 548216832, 'workers_cpu_seconds': 65085.71782800001, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-18 | 18 CMS Medicare Part D prescribers | address-2021/part-001.jsonl.gz | stream native structure | 77185024/? decoded bytes | 1s ago | 162742272 / 763665920 bytes |
| B-04 | 47 ACS 5-year county tables | 2012-2016/ia/0077/m.csv.gz | native profile | 4649/21675 assets | 13s ago | 180457472 / 784407552 bytes |
| B-05 | 59 FHWA National Highway System | native-2025.08.08-0420600.zip | native profile | 3446/6958 assets | 9320s ago | 205017088 / 792941056 bytes |

## Issues and next actions

- **census-0043**: No measurable worker progress during native profile for native-2025.08.08-0420600.zip Next: Agent diagnosis requested; this worker retains its current code and independent work continues.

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
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | profiled | done | done | 66 | 116 | Native evidence complete; shared analysis pending. |
| 2 | Census county population estimates | Complete with limitations | profiled | done | done | 1352 | 2039 | Native evidence complete; shared analysis pending. |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Native evidence complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Native evidence complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | profiled | done | done | 424 | 180 | Native evidence complete; shared analysis pending. |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 24 | Native evidence complete; shared analysis pending. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 8 | HIDTA county designations | Complete with limitations | profiled | done | done | 43 | 31 | Native evidence complete; shared analysis pending. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | profiled | done | done | 2275 | 47 | Native evidence complete; shared analysis pending. |
| 10 | CDC provisional county overdose counts | Complete with limitations | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | profiled | done | done | 46 | 90 | Native evidence complete; shared analysis pending. |
| 12 | CDC provisional overdose counts by drug class | Complete | profiled | done | done | 10 | 70 | Native evidence complete; shared analysis pending. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | profiled | done | done | 15 | 27 | Native evidence complete; shared analysis pending. |
| 14 | CDC opioid dispensing rates | Complete with limitations | profiled | done | done | 21 | 61 | Native evidence complete; shared analysis pending. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | profiled | done | done | 9 | 60 | Native evidence complete; shared analysis pending. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 40 | Native evidence complete; shared analysis pending. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 34 | Native evidence complete; shared analysis pending. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Reading native evidence: 77,185,024 decoded bytes |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | profiled | done | done | 237 | 2369 | Native evidence complete; shared analysis pending. |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 97 | Native evidence complete; shared analysis pending. |
| 28 | HRSA health center sites | Complete with limitations | profiled | done | done | 34 | 253 | Native evidence complete; shared analysis pending. |
| 29 | CMS Provider of Services file | Complete with limitations | profiled | done | done | 991 | 1416 | Native evidence complete; shared analysis pending. |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | profiled | done | done | 85 | 63 | Native evidence complete; shared analysis pending. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | profiled | done | done | 79 | 81 | Native evidence complete; shared analysis pending. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | profiled | done | done | 1147 | 168 | Native evidence complete; shared analysis pending. |
| 36 | BEA county personal income | Complete with limitations | profiled | done | done | 220 | 226 | Native evidence complete; shared analysis pending. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | profiled | done | done | 63 | 163 | Native evidence complete; shared analysis pending. |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 117 | Native evidence complete; shared analysis pending. |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 83 | Native evidence complete; shared analysis pending. |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 183 | Native evidence complete; shared analysis pending. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 34 | Native evidence complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 111 | Native evidence complete; shared analysis pending. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | profiled | done | done | 511 | 21714 | Native evidence complete; shared analysis pending. |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 549 | Native evidence complete; shared analysis pending. |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 87 | Native evidence complete; shared analysis pending. |
| 46 | FBI Crime Data Explorer | Complete with limitations | profiled | done | done | 1955 | 957 | Native evidence complete; shared analysis pending. |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Row 47: native evidence complete for 4,649/21,675 assets; examined 4,650 |
| 48 | CDC Social Vulnerability Index | Complete with limitations | profiled | done | done | 437 | 636 | Native evidence complete; shared analysis pending. |
| 49 | USDA rural-urban continuum codes | Complete | profiled | done | done | 11 | 49 | Native evidence complete; shared analysis pending. |
| 50 | FCC broadband data | Complete with limitations | profiled | done | done | 36 | 1722 | Native evidence complete; shared analysis pending. |
| 51 | MIT Election Lab county presidential returns | Complete | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 52 | Joint Economic Committee social capital index | Complete | profiled | done | done | 6 | 515 | Native evidence complete; shared analysis pending. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | profiled | done | done | 10 | 62 | Native evidence complete; shared analysis pending. |
| 54 | Census county adjacency file | Complete | profiled | done | done | 15 | 23 | Native evidence complete; shared analysis pending. |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Native evidence complete; shared analysis pending. |
| 56 | LEHD origin-destination files | Complete with limitations | profiled | done | done | 18440 | 88 | Native evidence complete; shared analysis pending. |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 797 | Native evidence complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 308 | Native evidence complete; shared analysis pending. |
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Row 59: native evidence complete for 3,446/6,958 assets; examined 6,950 |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | profiled | done | done | 27 | 48 | Native evidence complete; shared analysis pending. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 326c842f9d6e9a73b5b44081b82bfc0be07ed845 at 2026-12-13T06:57:50.826729+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 12178112283 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 468. Run estimate: USD 5.2558. Cumulative project estimate: USD 609.9345.
