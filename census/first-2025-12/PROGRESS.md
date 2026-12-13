# SubstanceNet census progress

Updated (UTC): 2026-12-13T01:02:57.807018+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T010237Z-census-bb5bc47d.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 20/54.
Artifacts inventoried: 66605/66605.
Tables described: 2138; schemas: 252; field definitions: 19142; finished stages: 1/6.
Native evidence: 3330/66605 applicable artifacts; products 401/21443; unfinished artifacts 63275; unfinished products 21042.
Failed: 0; blocked: 0; pending: 47; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 26 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **watching**; packets 0/40; model calls 0/40. Watching source failures and progress diagnostics; ordinary progress uses no model calls.
Last useful progress (UTC): 2026-12-13T01:02:57.744424+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7674576896 bytes; unreserved working RAM 6332293120 bytes; production free 109258321920 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 26, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300, 'memory_waiting_sources': [35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7545782272, 'unreserved_bytes': 83204096, 'reserved_bytes': 6376777728, 'active_reservations': 8, 'workers_resident_bytes': 256376832, 'workers_cpu_seconds': 17.081975, 'memory_yields': 0, 'operations': {'B:row-2:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 791536640, 'resident_bytes': 36614144, 'peak_resident_bytes': 36614144, 'cpu_seconds': 2.95, 'pid': 967024, 'virtual_bytes': 46501888, 'processes': 1, 'memory_allowance_bytes': 791536640, 'elapsed_seconds': 4.007}, 'B:row-5:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 791536640, 'resident_bytes': 34668544, 'peak_resident_bytes': 34668544, 'cpu_seconds': 2.83, 'pid': 967027, 'virtual_bytes': 44675072, 'processes': 1, 'memory_allowance_bytes': 791536640, 'elapsed_seconds': 4.208}, 'B:row-18:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 792750592, 'resident_bytes': 31117312, 'peak_resident_bytes': 31117312, 'cpu_seconds': 1.69, 'pid': 967042, 'virtual_byte
Measured process resources: {'process_cpu_seconds': 30.872, 'parent_cpu_seconds': 12.77, 'process_cpu_equivalents': 3.913, 'process_resident_bytes': 320913408, 'parent_resident_bytes': 62836736, 'workers_resident_bytes': 258076672, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7545782272, 'unreserved_bytes': 84903936, 'reserved_bytes': 6376777728, 'active_reservations': 8, 'workers_resident_bytes': 258076672, 'workers_cpu_seconds': 18.101975, 'memory_yields': 0}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-02 | 2 Census county population estimates | CC-EST2020-AGESEX-01.csv | native profile | 0/1352 assets | 1s ago | 36622336 / 791536640 bytes |
| B-05 | 5 HUD Continuum of Care boundary files | cart-2017-offset-0240.json | native profile | 97/424 assets | 0s ago | 34668544 / 791536640 bytes |
| B-08 | 18 CMS Medicare Part D prescribers | address-2017/manifest.json | metadata profile | 0/150 assets | 2s ago | 31334400 / 792750592 bytes |
| B-04 | 22 DEA ARCOS retail drug summary reports |  | native tables, fields and coverage | ?/?  | 2s ago | 31739904 / 799685120 bytes |
| B-03 | 28 HRSA health center sites | private-production/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-8o_oywh4/archive-search.original | native profile | 21/34 assets | 0s ago | 29872128 / 799847936 bytes |
| B-07 | 29 CMS Provider of Services file |  | native tables, fields and coverage | ?/?  | 1s ago | 35913728 / 799118336 bytes |
| B-06 | 33 Census Small Area Health Insurance Estimates | annual-coverage.json | native profile | 0/85 assets | 0s ago | 28807168 / 800446464 bytes |
| B-01 | 34 BLS Local Area Unemployment Statistics | county-01.csv.gz | native profile | 0/79 assets | 0s ago | 28438528 / 801856000 bytes |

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
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 97 | Native evidence complete; shared analysis pending. |
| 28 | HRSA health center sites | Complete with limitations | running | done | pending | 34 | 0 | Row 28: native evidence complete for 21/34 assets; examined 25 |
| 29 | CMS Provider of Services file | Complete with limitations | running | done | pending | 991 | 0 | Inventory complete. |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | running | done | pending | 85 | 0 | Row 33: native evidence complete for 0/85 assets; examined 0 |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | running | done | pending | 79 | 0 | Row 34: native evidence complete for 0/79 assets; examined 0 |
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
Last confirmed remote checkpoint before this report: 9d98e2cc8046ead94d2e1191648ce1ee159120f0 at 2026-12-13T01:02:51.422196+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 16384 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.6787.
