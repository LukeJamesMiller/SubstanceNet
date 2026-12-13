# SubstanceNet census progress

Updated (UTC): 2026-12-13T15:04:30.889834+00:00
State: **running**. Stage: **B — source metadata, sizes, types and temporal coverage**.
Snapshot: first-2025-12. Run: 20261213T134952Z-census-bc69361c.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 53/54.
Artifacts inventoried: 66605/66605.
Tables described: 120784; schemas: 6054; field definitions: 245457; finished stages: 1/6.
Artifact evidence: 66591/66605 applicable artifacts; products 21355/21363; unfinished artifacts 14; unfinished products 8.
Failed: 0; blocked: 0; pending: 54; limited: 0.

Current activity: source metadata, sizes, types and temporal coverage: 1 sources active; 0 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **activated**; packets 6/unlimited; model calls 169/unlimited. Verified stage B correction committed for rows 47; 0 selected sources still need work.
Last useful progress (UTC): 2026-12-13T15:02:53.822369+00:00
Workers: 1/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7592992768 bytes; unreserved working RAM 5501702656 bytes; production free 20494897152 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7598841856, 'unreserved_bytes': 5507551744, 'reserved_bytes': 782441984, 'active_reservations': 1, 'workers_resident_bytes': 33329152, 'workers_cpu_seconds': 4244.166169000002, 'memory_yields': 10, 'operations': {'B:row-47:d28ea2ecdc53f6b03c07df29079a249d45198de66d7aa4b62b7b966ac0aa6ef2': {'allowance_bytes': 782441984, 'resident_bytes': 33329152, 'peak_resident_bytes': 33329152, 'cpu_seconds': 6.92, 'pid': 1309469, 'virtual_bytes': 42434560, 'processes': 1, 'memory_allowance_bytes': 782441984, 'elapsed_seconds': 7.035}}}}
Measured process resources: {'process_cpu_seconds': 4515.016, 'parent_cpu_seconds': 270.85, 'process_cpu_equivalents': 1.047, 'process_resident_bytes': 163942400, 'parent_resident_bytes': 130613248, 'workers_resident_bytes': 33329152, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7597776896, 'unreserved_bytes': 5506486784, 'reserved_bytes': 782441984, 'active_reservations': 1, 'workers_resident_bytes': 33329152, 'workers_cpu_seconds': 4244.166169000002, 'memory_yields': 10}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-18 | 47 ACS 5-year county tables |  | source metadata, sizes, types and temporal coverage | ?/?  | 7s ago | 33329152 / 782441984 bytes |

## Issues and next actions

- **census-0001**: Sustained metadata processing cost for row 47: 300s elapsed, 298.18s CPU; assess metadata reuse, batching and partitioning Next: Agent throughput diagnosis requested; current work and durable checkpoints remain available.
- **census-0002**: WorkerMemoryPressure: Worker needs a smaller working set; automatic memory retries were insufficient. The repair agent can revise this worker. Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0003**: Sustained metadata processing cost for row 47: 300s elapsed, 297.95s CPU; assess metadata reuse, batching and partitioning Next: Agent throughput diagnosis requested; current work and durable checkpoints remain available.
- **census-0004**: WorkerMemoryPressure: Worker needs a smaller working set; automatic memory retries were insufficient. The repair agent can revise this worker. Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0005**: WorkerMemoryPressure: Worker needs a smaller working set; automatic memory retries were insufficient. The repair agent can revise this worker. Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0006**: RuntimeError: 2016_5yr_Summary_FileTemplates.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/2016_5yr_Summary_FileTemplates.zip; 2016_ACS_Geography_Files.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/2016_ACS_Geography_Files.zip; 5YRData.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/5YRData.zip at substancenet_execution_census.py:1329 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0007**: RuntimeError: ACS20245YR_Table_Shells.txt: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/ACS20245YR_Table_Shells.txt; All_Geographies_Not_Tracts_Block_Groups.tar.gz: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/All_Geographies_Not_Tracts_Block_Groups.tar.gz; Geos20245YR.txt: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/Geos20245YR.txt at substancenet_execution_census.py:1329 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0008**: RuntimeError: native-2017/2017_5yr_Summary_FileTemplates.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/native-2017/2017_5yr_Summary_FileTemplates.zip; native-2017/2017_ACS_Geography_Files.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/native-2017/2017_ACS_Geography_Files.zip; native-2018/2018_5yr_Summary_FileTemplates.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/native-2018/2018_5yr_Summary_FileTemplates.zip at substancenet_execution_census.py:1329 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.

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
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 187457 | RuntimeError: native-2017/2017_5yr_Summary_FileTemplates.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/native-2017/2017_5yr_Summary_FileTemplates.zip; native-2017/2017_ACS_Geography_Files.zip: ReaderUnavailable: Acquired remote object has no linked retained schema or confirmed local descriptor \| affected evidence: snapshots/first-2025-12/row_47/native-2017/2017_ACS_Geography_Files.z |
| 48 | CDC Social Vulnerability Index | Complete with limitations | profiled | done | done | 437 | 636 | Source census metadata complete; shared analysis pending. |
| 49 | USDA rural-urban continuum codes | Complete | profiled | done | done | 11 | 49 | Source census metadata complete; shared analysis pending. |
| 50 | FCC broadband data | Complete with limitations | profiled | done | done | 36 | 1722 | Source census metadata complete; shared analysis pending. |
| 51 | MIT Election Lab county presidential returns | Complete | profiled | done | done | 9 | 30 | Source census metadata complete; shared analysis pending. |
| 52 | Joint Economic Committee social capital index | Complete | profiled | done | done | 6 | 515 | Source census metadata complete; shared analysis pending. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | profiled | done | done | 10 | 62 | Source census metadata complete; shared analysis pending. |
| 54 | Census county adjacency file | Complete | profiled | done | done | 15 | 23 | Source census metadata complete; shared analysis pending. |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Source census metadata complete; shared analysis pending. |
| 56 | LEHD origin-destination files | Complete with limitations | profiled | done | done | 18440 | 88 | Source census metadata complete; shared analysis pending. |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 797 | Source census metadata complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 308 | Source census metadata complete; shared analysis pending. |
| 59 | FHWA National Highway System | Complete | profiled | done | done | 6958 | 3494 | Source census metadata complete; shared analysis pending. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | profiled | done | done | 27 | 48 | Source census metadata complete; shared analysis pending. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 6344e16d6d6f4de0f757bbdbfe8716dfc8c89d79 at 2026-12-13T15:04:25.675530+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 1382205235 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 169. Run estimate: USD 2.8907. Cumulative project estimate: USD 612.8252.
