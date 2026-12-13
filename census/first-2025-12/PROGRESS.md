# SubstanceNet census progress

Updated (UTC): 2026-12-13T00:22:18.183901+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261213T002205Z-census-b64e2f12.

Sources fully assessed: **0/55**. Inventoried: 46/55. Data-bearing sources profiled: 0/54.
Artifacts inventoried: 40240; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Native evidence: 0/40240 applicable artifacts; products 0/16237; unfinished artifacts 40240; unfinished products 16237.
Failed: 0; blocked: 0; pending: 53; limited: 0.

Current activity: acquisition inventory: 8 sources active; 7 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/40; model calls 0/40. Watching source failures and progress diagnostics; ordinary progress uses no model calls.
Last useful progress (UTC): 2026-12-13T00:22:18.109746+00:00
Workers: 3/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7667388416 bytes; unreserved working RAM 5563828736 bytes; production free 112834252800 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 7, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300, 'memory_waiting_sources': [54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7668207616, 'unreserved_bytes': 3982825984, 'reserved_bytes': 2376177152, 'active_reservations': 3, 'workers_resident_bytes': 32972800, 'workers_cpu_seconds': 5.321389999999997, 'memory_yields': 0, 'operations': {'A:row-51:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 790650880, 'resident_bytes': 32972800, 'peak_resident_bytes': 32972800, 'cpu_seconds': 0.09, 'pid': 962453, 'virtual_bytes': 42995712, 'processes': 1, 'memory_allowance_bytes': 790650880, 'elapsed_seconds': 0.126}, 'A:row-52:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 790650880, 'resident_bytes': 0, 'peak_resident_bytes': 0, 'cpu_seconds': 0}, 'A:row-53:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 794875392, 'resident_bytes': 0, 'peak_resident_bytes': 0, 'cpu_seconds': 0}}}}
Measured process resources: {'process_cpu_seconds': 12.976, 'parent_cpu_seconds': 7.55, 'process_cpu_equivalents': 0.378, 'process_resident_bytes': 79740928, 'parent_resident_bytes': 46678016, 'workers_resident_bytes': 33062912, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7668207616, 'unreserved_bytes': 4773566976, 'reserved_bytes': 1585526272, 'active_reservations': 2, 'workers_resident_bytes': 33062912, 'workers_cpu_seconds': 5.426062999999997, 'memory_yields': 0}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-03 | 51 MIT Election Lab county presidential returns |  | checkpoint reuse | ?/?  | 0s ago | 32972800 / 790650880 bytes |
| A-01 | 52 Joint Economic Committee social capital index |  | acquisition inventory | ?/?  | 0s ago | ? / 790650880 bytes |
| A-04 | 53 Opportunity Insights Social Capital Atlas |  | acquisition inventory | ?/?  | 0s ago | ? / 794875392 bytes |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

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
| 11 | NCHS model-based county overdose rates | Complete with limitations | inventoried | done | pending | 46 | 0 | Inventory complete. |
| 12 | CDC provisional overdose counts by drug class | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 14 | CDC opioid dispensing rates | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | inventoried | done | pending | 21 | 0 | Inventory complete. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | inventoried | done | pending | 150 | 0 | Inventory complete. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | inventoried | done | pending | 50 | 0 | Inventory complete. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | inventoried | done | pending | 237 | 0 | Inventory complete. |
| 23 | CBP nationwide drug seizures | Complete | inventoried | done | pending | 19 | 0 | Inventory complete. |
| 24 | CDC AtlasPlus | Complete with limitations | inventoried | done | pending | 25 | 0 | Inventory complete. |
| 26 | CMS NPPES provider registry | Excluded from first version | inventoried | done | pending | 266 | 0 | Inventory complete. |
| 27 | HRSA shortage area designations | Complete with limitations | inventoried | done | pending | 101 | 0 | Inventory complete. |
| 28 | HRSA health center sites | Complete with limitations | inventoried | done | pending | 34 | 0 | Inventory complete. |
| 29 | CMS Provider of Services file | Complete with limitations | inventoried | done | pending | 991 | 0 | Inventory complete. |
| 32 | CDC PLACES | Complete | inventoried | done | pending | 30 | 0 | Inventory complete. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | inventoried | done | pending | 85 | 0 | Inventory complete. |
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
| 52 | Joint Economic Committee social capital index | Complete | running | pending | pending | 0 | 0 | The static workbook is reconstructed. No annual values inferred. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | running | pending | pending | 0 | 0 | County file reconstructed; retain the license and both citations with any distribution. |
| 54 | Census county adjacency file | Complete | pending | pending | pending | 0 | 0 | Four inventoried editions reconstructed. No interpolated adjacency for unlisted years. |
| 55 | ACS county-to-county commuting flows | Complete | pending | pending | pending | 0 | 0 | Eight county-pair workbooks reconstructed. Survey windows are pooled periods. |
| 56 | LEHD origin-destination files | Complete with limitations | pending | pending | pending | 0 | 0 | 4,764 original archives and all 48 annual job-type county-flow tables are already registered for 2017–2024. Existing post-2020 collection is reused. Alaska and Michigan gaps and the unverified 2025 period remain explicit limitations; the stale progress description is reconciled with usable registered outputs. |
| 57 | IRS county-to-county migration | Complete with limitations | pending | pending | pending | 0 | 0 | Both county directions in all eight listed filing-year bundles reconstruct. The last pair is 2023–2024. The latest release published before January 2017 is unverified. |
| 58 | ACS county-to-county migration flows | Complete with limitations | pending | pending | pending | 0 | 0 | [21 reconstructed workbooks](acs-migration/closure.md). The final county-pair window is 2016–2020. No previous-state substitution under Q-025. |
| 59 | FHWA National Highway System | Complete | pending | pending | pending | 0 | 0 | Both authorized editions reconstructed with complete original metadata. No county overlay at collection. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | pending | pending | pending | 0 | 0 | All four [monthly tables](../snapshots/first-2025-12/row_61/monthly-table-issues.json) reconstruct. Each has 339,336 study-period county-months. No pre-2017 vintage verified; native NOAA codes are not Census codes. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 2119e6898b64168c38ecc42b7bd90a9f4d6683a4 at 2026-12-13T00:22:09.224319+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.2589.
