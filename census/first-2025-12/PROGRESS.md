# SubstanceNet census progress

Updated (UTC): 2026-12-12T23:00:14.245313+00:00
State: **running**. Stage: **A — acquisition inventory**.
Snapshot: first-2025-12. Run: 20261212T230004Z-census-ceaa95f9.

Sources fully assessed: **0/55**. Inventoried: 48/55. Data-bearing sources profiled: 0/54.
Artifacts inventoried: 9659; total not yet fixed.
Tables described: 0; schemas: 0; field definitions: 0; finished stages: 0/6.
Native evidence: 0/9659 applicable artifacts; products 0/2131; unfinished artifacts 9659; unfinished products 2131.
Failed: 0; blocked: 0; pending: 48; limited: 0.

Current activity: acquisition inventory: 7 sources active; 0 queued; 0 unresolved failures. Agent review waits for a new actionable issue.
Stop reason: none
Repair supervisor: **held**; packets 0/40; model calls 0/40. The shared ledger has an unresolved model request; no further charge is admitted.
Last useful progress (UTC): 2026-12-12T23:00:14.206361+00:00
Workers: 7/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7645265920 bytes; unreserved working RAM 3239747072 bytes; production free 133562126336 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [], 'repair_running': False, 'failed_sources': [], 'restarting_sources': [], 'stall_diagnosis_seconds': 300, 'memory_waiting_sources': [], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7561887744, 'unreserved_bytes': 841092096, 'reserved_bytes': 5614728192, 'active_reservations': 7, 'workers_resident_bytes': 236109824, 'workers_cpu_seconds': 24.441665, 'memory_yields': 0, 'operations': {'A:row-1:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 799227904, 'resident_bytes': 33869824, 'peak_resident_bytes': 33869824, 'cpu_seconds': 5.9, 'pid': 952344, 'virtual_bytes': 43507712, 'processes': 1, 'memory_allowance_bytes': 799227904, 'elapsed_seconds': 8.321}, 'A:row-44:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 800554496, 'resident_bytes': 33685504, 'peak_resident_bytes': 33685504, 'cpu_seconds': 2.37, 'pid': 952610, 'virtual_bytes': 43315200, 'processes': 1, 'memory_allowance_bytes': 800554496, 'elapsed_seconds': 3.376}, 'A:row-46:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 800472576, 'resident_bytes': 34009088, 'peak_resident_bytes': 34009088, 'cpu_seconds': 1.64, 'pid': 952614, 'virtual_bytes': 43483136, 'processes': 1, 'memory_allowance_bytes': 800472576, 'elapsed_seconds': 2.996}, 'A:row-4
Measured process resources: {'process_cpu_seconds': 31.202, 'parent_cpu_seconds': 5.46, 'process_cpu_equivalents': 3.789, 'process_resident_bytes': 253231104, 'parent_resident_bytes': 50712576, 'workers_resident_bytes': 202518528, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7570010112, 'unreserved_bytes': 815623168, 'reserved_bytes': 5614728192, 'active_reservations': 7, 'workers_resident_bytes': 202518528, 'workers_cpu_seconds': 25.741664999999998, 'memory_yields': 0}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| A-01 | 1 Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk |  | acquisition inventory | ?/?  | 8s ago | 33869824 / 799227904 bytes |
| A-04 | 44 HUD Point-in-Time counts |  | acquisition inventory | ?/?  | 3s ago | 33685504 / 800554496 bytes |
| A-08 | 46 FBI Crime Data Explorer |  | checkpoint reuse | ?/?  | 0s ago | 34013184 / 800472576 bytes |
| A-06 | 47 ACS 5-year county tables |  | acquisition inventory | ?/?  | 3s ago | 33939456 / 802393600 bytes |
| A-07 | 56 LEHD origin-destination files |  | acquisition inventory | ?/?  | 1s ago | 33562624 / 803952640 bytes |
| A-05 | 58 ACS county-to-county migration flows |  | checkpoint reuse | ?/?  | 0s ago | 0 / 804798464 bytes |
| A-03 | 59 FHWA National Highway System |  | acquisition inventory | ?/?  | 1s ago | 33447936 / 803328512 bytes |

## Issues and next actions

No active execution issues. Source limitations are retained in the source table and catalogs.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | running | pending | pending | 0 | 0 | Annual lists cover every study vintage. Change notes group 2014–2020; release timing is not an effective date. The Connecticut crosswalk supplies identifiers, not weights. [Reconstruction checks](../results/archive/2026-12/20261203T210841Z-8a6345a0.md#annual-census-estimates-geography-workbooks). |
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
| 44 | HUD Point-in-Time counts | Complete with limitations | running | pending | pending | 0 | 0 | [All 3,486 available local reports parsed](hud-point-in-time/closure.md). Fourteen roster-derived addresses returned HTTP 404. The 2016 local predecessor data are unavailable on the tested routes. |
| 45 | Eviction Lab | Complete with limitations | inventoried | done | pending | 40 | 0 | Inventory complete. |
| 46 | FBI Crime Data Explorer | Complete with limitations | running | pending | pending | 0 | 0 | Reusing completed inventory/native evidence receipt |
| 47 | ACS 5-year county tables | Complete with limitations | running | pending | pending | 0 | 0 | 21/21 native originals for the 2017–2023 editions are registered; 7/7 native county-reader descriptors are registered. Previously validated 2016 sequence pairs: 6344/6344; 2024 county tables: 1199/1199. Five-year pooled periods and estimates/margins remain separate. The 2021–2025 five-year edition is scheduled for January 2027 and is excluded from this first collection as unreleased. Unpublished 2015 staging is not unfinished study-period work. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Inventory complete. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Inventory complete. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Inventory complete. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 54 | Census county adjacency file | Complete | inventoried | done | pending | 15 | 0 | Inventory complete. |
| 55 | ACS county-to-county commuting flows | Complete | inventoried | done | pending | 29 | 0 | Inventory complete. |
| 56 | LEHD origin-destination files | Complete with limitations | running | pending | pending | 0 | 0 | 4,764 original archives and all 48 annual job-type county-flow tables are already registered for 2017–2024. Existing post-2020 collection is reused. Alaska and Michigan gaps and the unverified 2025 period remain explicit limitations; the stale progress description is reconciled with usable registered outputs. |
| 57 | IRS county-to-county migration | Complete with limitations | inventoried | done | pending | 35 | 0 | Inventory complete. |
| 58 | ACS county-to-county migration flows | Complete with limitations | running | pending | pending | 0 | 0 | Reusing completed inventory/native evidence receipt |
| 59 | FHWA National Highway System | Complete | running | pending | pending | 0 | 0 | Both authorized editions reconstructed with complete original metadata. No county overlay at collection. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Inventory complete. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 0b6cba78ef05b73bc4fadfd6cb4543c5278ab6e7 at 2026-12-12T23:00:08.870548+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 0 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.2589.
