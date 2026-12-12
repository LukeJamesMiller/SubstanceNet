# SubstanceNet census progress

Updated (UTC): 2026-12-12T23:33:29.005188+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261212T233300Z-census-bda6d7ac.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 19/54.
Artifacts inventoried: 66605/66605.
Tables described: 2112; schemas: 234; field definitions: 19045; finished stages: 1/6.
Native evidence: 3307/66605 applicable artifacts; products 383/21444; unfinished artifacts 63298; unfinished products 21061.
Failed: 0; blocked: 0; pending: 47; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 27 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/40; model calls 0/40. Watching source failures and progress diagnostics; ordinary progress uses no model calls.
Last useful progress (UTC): 2026-12-12T23:33:28.800358+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7665762304 bytes; unreserved working RAM 6323335168 bytes; production free 119695880192 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 27, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300, 'memory_waiting_sources': [34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7477194752, 'unreserved_bytes': 78202880, 'reserved_bytes': 6336940032, 'active_reservations': 8, 'workers_resident_bytes': 280125440, 'workers_cpu_seconds': 19.272336000000003, 'memory_yields': 0, 'operations': {'B:row-2:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 790416896, 'resident_bytes': 38305792, 'peak_resident_bytes': 38305792, 'cpu_seconds': 3.06, 'pid': 958824, 'virtual_bytes': 47771648, 'processes': 1, 'memory_allowance_bytes': 790416896, 'elapsed_seconds': 4.083}, 'B:row-5:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 790416896, 'resident_bytes': 36290560, 'peak_resident_bytes': 36290560, 'cpu_seconds': 2.69, 'pid': 958827, 'virtual_bytes': 45924352, 'processes': 1, 'memory_allowance_bytes': 790416896, 'elapsed_seconds': 4.08}, 'B:row-18:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 788216832, 'resident_bytes': 33554432, 'peak_resident_bytes': 33554432, 'cpu_seconds': 1.43, 'pid': 958840, '
Measured process resources: {'process_cpu_seconds': 33.932, 'parent_cpu_seconds': 13.73, 'process_cpu_equivalents': 4.062, 'process_resident_bytes': 347811840, 'parent_resident_bytes': 67473408, 'workers_resident_bytes': 280338432, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7477194752, 'unreserved_bytes': 78415872, 'reserved_bytes': 6336940032, 'active_reservations': 8, 'workers_resident_bytes': 280338432, 'workers_cpu_seconds': 20.202336000000003, 'memory_yields': 0}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-02 | 2 Census county population estimates | CC-EST2020-AGESEX-01.csv | native profile | 0/1352 assets | 1s ago | 38305792 / 790416896 bytes |
| B-05 | 5 HUD Continuum of Care boundary files | cart-2017-offset-0240.json | native profile | 97/424 assets | 0s ago | 36364288 / 790416896 bytes |
| B-04 | 18 CMS Medicare Part D prescribers | address-2017/manifest.json | metadata profile | 0/150 assets | 2s ago | 33554432 / 788216832 bytes |
| B-03 | 22 DEA ARCOS retail drug summary reports |  | native tables, fields and coverage | ?/?  | 2s ago | 33492992 / 788696064 bytes |
| B-08 | 27 HRSA shortage area designations | private-production/execution/e9ec1268e482f85d/workflows/substancenet-first-2025-12/row27-final-targets/replays/report.json | native profile | 99/101 assets | 0s ago | 33640448 / 795655680 bytes |
| B-01 | 28 HRSA health center sites | 2021-03-17-dictionary.csv.gz | native profile | 0/34 assets | 1s ago | 33558528 / 792187392 bytes |
| B-07 | 29 CMS Provider of Services file |  | native tables, fields and coverage | ?/?  | 1s ago | 37777408 / 795177984 bytes |
| B-06 | 33 Census Small Area Health Insurance Estimates | annual-coverage.json | metadata profile | 0/85 assets | 0s ago | 33644544 / 796172288 bytes |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | profiled | done | done | 66 | 116 | Native evidence complete; shared analysis pending. |
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: native evidence complete for 0/1,352 assets; examined 0 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Native evidence complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Native evidence complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | running | done | pending | 424 | 0 | Row 5: native evidence complete for 97/424 assets; examined 100 |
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
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Row 18: extracting retained schemas and field documentation |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | running | done | pending | 237 | 0 | Inventory complete. |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | running | done | pending | 101 | 0 | Row 27: native evidence complete for 99/101 assets; examined 100 |
| 28 | HRSA health center sites | Complete with limitations | running | done | pending | 34 | 0 | Row 28: native evidence complete for 0/34 assets; examined 0 |
| 29 | CMS Provider of Services file | Complete with limitations | running | done | pending | 991 | 0 | Inventory complete. |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | running | done | pending | 85 | 0 | Row 33: extracting retained schemas and field documentation |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | inventoried | done | pending | 79 | 0 | Inventory complete. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | inventoried | done | pending | 1147 | 0 | Inventory complete. |
| 36 | BEA county personal income | Complete with limitations | inventoried | done | pending | 220 | 0 | Inventory complete. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | inventoried | done | pending | 63 | 0 | Inventory complete. |
| 38 | Census County Business Patterns | Complete | inventoried | done | pending | 148 | 0 | Inventory complete. |
| 39 | Census SNAP recipient estimates | Complete with limitations | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 40 | HUD Fair Market Rents | Complete with limitations | inventoried | done | pending | 361 | 0 | Inventory complete. |
| 41 | FHFA House Price Index | Complete with limitations | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 42 | Census Building Permits Survey | Complete with limitations | inventoried | done | pending | 40 | 0 | Inventory complete. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | inventoried | done | pending | 511 | 0 | Inventory complete. |
| 44 | HUD Point-in-Time counts | Complete with limitations | inventoried | done | pending | 7007 | 0 | Inventory complete. |
| 45 | Eviction Lab | Complete with limitations | inventoried | done | pending | 40 | 0 | Inventory complete. |
| 46 | FBI Crime Data Explorer | Complete with limitations | inventoried | done | pending | 1955 | 0 | Inventory complete. |
| 47 | ACS 5-year county tables | Complete with limitations | inventoried | done | pending | 21675 | 0 | Inventory complete. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Inventory complete. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Inventory complete. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Inventory complete. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Inventory complete. |
| 56 | LEHD origin-destination files | Complete with limitations | inventoried | done | pending | 18440 | 0 | Inventory complete. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Inventory complete. |
| 58 | ACS county-to-county migration flows | Complete with limitations | inventoried | done | pending | 845 | 0 | Inventory complete. |
| 59 | FHWA National Highway System | Complete | inventoried | done | pending | 6958 | 0 | Inventory complete. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Inventory complete. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 4918092c5442c6caea2c93c34101f5759c17105d at 2026-12-12T23:33:20.130007+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 8192 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.2589.
