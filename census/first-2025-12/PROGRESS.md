# SubstanceNet census progress

Updated (UTC): 2026-12-12T23:33:37.851727+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261212T233300Z-census-bda6d7ac.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 20/54.
Artifacts inventoried: 66605/66605.
Tables described: 2381; schemas: 298; field definitions: 19677; finished stages: 1/6.
Native evidence: 4006/66605 applicable artifacts; products 592/21444; unfinished artifacts 62599; unfinished products 20852.
Failed: 5; blocked: 0; pending: 43; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 22 queued; 5 unresolved failures. Agent reviewing rows 27, 28, 33, 34, 37.
Stop reason: none
Repair supervisor: **blocked**; packets 4/40; model calls 4/40. AuthenticationError: Error code: 401 - Incorrect API key provided: ghp_els6*******************************************************************************************************************************************************************UOAA. You can find your API key at https://platform.openai.com/account/api-keys.
Last useful progress (UTC): 2026-12-12T23:33:37.472897+00:00
Workers: 7/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7453630464 bytes; unreserved working RAM 61013504 bytes; production free 119602323456 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 22, 'repair_targets': [27, 28, 33, 34, 37], 'repair_running': True, 'failed_sources': [27, 28, 33, 34, 37], 'restarting_sources': [], 'stall_diagnosis_seconds': 300, 'memory_waiting_sources': [39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 61], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7461441536, 'unreserved_bytes': 833759744, 'reserved_bytes': 5540853248, 'active_reservations': 7, 'workers_resident_bytes': 255348736, 'workers_cpu_seconds': 51.225012, 'memory_yields': 0, 'operations': {'B:row-2:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 790416896, 'resident_bytes': 38555648, 'peak_resident_bytes': 38555648, 'cpu_seconds': 7.42, 'pid': 958824, 'virtual_bytes': 48074752, 'processes': 1, 'memory_allowance_bytes': 790416896, 'elapsed_seconds': 13.077}, 'B:row-5:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 790416896, 'resident_bytes': 37376000, 'peak_resident_bytes': 37376000, 'cpu_seconds': 6.92, 'pid': 958827, 'virtual_bytes': 46956544, 'processes': 1, 'memory_allowance_bytes': 790416896, 'elapsed_seconds': 12.838}, 'B:row-18:6e3340f8ca78920f4214e8a9c8a2e144895b752d95e62375c153524daa61c5d5': {'allowance_bytes': 788216832, 'resident_bytes': 34701312, 'peak_resident_bytes': 34701312, 'cpu_seconds': 5.56, 'pid':
Measured process resources: {'process_cpu_seconds': 67.845, 'parent_cpu_seconds': 16.3, 'process_cpu_equivalents': 4.034, 'process_resident_bytes': 359108608, 'parent_resident_bytes': 103727104, 'workers_resident_bytes': 255381504, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7461441536, 'unreserved_bytes': 833792512, 'reserved_bytes': 5540853248, 'active_reservations': 7, 'workers_resident_bytes': 255381504, 'workers_cpu_seconds': 51.545012, 'memory_yields': 0}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-02 | 2 Census county population estimates | CC-EST2020-AGESEX-37.csv.sidecar.json | native profile | 100/1352 assets | 1s ago | 38555648 / 790416896 bytes |
| B-05 | 5 HUD Continuum of Care boundary files | cart-2022-offset-0024.json | native profile | 322/424 assets | 0s ago | 37376000 / 790416896 bytes |
| B-04 | 18 CMS Medicare Part D prescribers | address-2019/part-001.jsonl.gz | native profile | 25/150 assets | 2s ago | 34701312 / 788216832 bytes |
| B-03 | 22 DEA ARCOS retail drug summary reports |  | native tables, fields and coverage | ?/?  | 11s ago | 34832384 / 788696064 bytes |
| B-07 | 29 CMS Provider of Services file | address-tables/iqies/2025-01-01/manifest.json | metadata profile | 100/991 assets | 5s ago | 38268928 / 795177984 bytes |
| B-01 | 35 BLS Quarterly Census of Employment and Wages | 2018-part-00662-checks.json | metadata profile | 200/1147 assets | 4s ago | 37515264 / 793218560 bytes |
| B-06 | 36 BEA county personal income | companions/ND-schema.json | metadata profile | 100/220 assets | 4s ago | 34131968 / 794710016 bytes |

## Issues and next actions

- **census-0001**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:181 (text_profile) \| affected evidence: snapshots/first-2025-12/row_27/ODbL-1.0.txt at substancenet_execution_census.py:1050 (source_worker) Next: AuthenticationError: Error code: 401 - Incorrect API key provided: ghp_els6*******************************************************************************************************************************************************************UOAA. You can find your API key at https://platform.openai.com/account/api-keys.
- **census-0002**: RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv; ReaderUnavailable: A native original reader or exact retained schema is still required for private-production/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-1ey21vz0/official-site-map.original at substancenet_census_inventory.py:1408 (profile_source) \| affected evidence: private-production/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5a609-a887f2e7fc56/private_quarantine/substancenet-row28-quarantine-1ey21vz0/official-site-map.original at substancenet_execution_census.py:1050 (source_worker) Next: AuthenticationError: Error code: 401 - Incorrect API key provided: ghp_els6*******************************************************************************************************************************************************************UOAA. You can find your API key at https://platform.openai.com/account/api-keys.
- **census-0003**: RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2015-csv.zip at substancenet_execution_census.py:1050 (source_worker) Next: AuthenticationError: Error code: 401 - Incorrect API key provided: ghp_els6*******************************************************************************************************************************************************************UOAA. You can find your API key at https://platform.openai.com/account/api-keys.
- **census-0004**: RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type.txt.sidecar.json; Native structure for acquired remote object la.data.64.County.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.data.64.County.txt.sidecar.json at substancenet_execution_census.py:1050 (source_worker) Next: AuthenticationError: Error code: 401 - Incorrect API key provided: ghp_els6*******************************************************************************************************************************************************************UOAA. You can find your API key at https://platform.openai.com/account/api-keys.
- **census-0005**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:181 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:181 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:181 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est17all.txt at substancenet_execution_census.py:1050 (source_worker) Next: AuthenticationError: Error code: 401 - Incorrect API key provided: ghp_els6*******************************************************************************************************************************************************************UOAA. You can find your API key at https://platform.openai.com/account/api-keys.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | profiled | done | done | 66 | 116 | Native evidence complete; shared analysis pending. |
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: native evidence complete for 100/1,352 assets; examined 100 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 65 | Native evidence complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 104 | Native evidence complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | running | done | pending | 424 | 0 | Row 5: native evidence complete for 322/424 assets; examined 325 |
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
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Row 18: native evidence complete for 25/150 assets; examined 25 |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | running | done | pending | 237 | 0 | Inventory complete. |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | failed | done | pending | 101 | 97 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:181 (text_profile) \| affected evidence: snapshots/first-2025-12/row_27/ODbL-1.0.txt at substancenet_execution_census.py:1050 (source_worker) |
| 28 | HRSA health center sites | Complete with limitations | failed | done | pending | 34 | 197 | RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:204 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv; ReaderUnavailable: A native original reader or exact retained sch |
| 29 | CMS Provider of Services file | Complete with limitations | running | done | pending | 991 | 0 | Row 29: extracting retained schemas and field documentation |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | failed | done | pending | 85 | 37 | RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | failed | done | pending | 79 | 53 | RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | running | done | pending | 1147 | 0 | Row 35: extracting retained schemas and field documentation |
| 36 | BEA county personal income | Complete with limitations | running | done | pending | 220 | 0 | Row 36: extracting retained schemas and field documentation |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | failed | done | pending | 63 | 131 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:181 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:181 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requ |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 117 | Native evidence complete; shared analysis pending. |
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
Last confirmed remote checkpoint before this report: 025e33d7e59a3eef6266abcdf195267b7be1bbf7 at 2026-12-12T23:33:32.517630+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 417818 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 4. Run estimate: USD 0.0000. Cumulative project estimate: USD 604.2589.
