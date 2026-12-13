# SubstanceNet census progress

Updated (UTC): 2026-12-13T02:26:10.918009+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T020306Z-census-4a16f176.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 42/54.
Artifacts inventoried: 66605/66605.
Tables described: 40974; schemas: 3008; field definitions: 53648; finished stages: 1/6.
Artifact evidence: 36928/66605 applicable artifacts; products 3188/21376; unfinished artifacts 29677; unfinished products 18188.
Failed: 8; blocked: 0; pending: 43; limited: 0.

Current activity: native tables, fields and coverage: 4 sources active; 0 queued; 8 unresolved failures. Agent reviewing rows 2, 34, 35, 36, 37, 46, 56, 61.
Stop reason: none
Repair supervisor: **repairing**; packets 9/unlimited; model calls 106/unlimited. Census repair: development shell start — Check whether SQL contains independent tables or inline data
Last useful progress (UTC): 2026-12-13T02:26:10.605265+00:00
Workers: 4/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7134453760 bytes; unreserved working RAM 3203896320 bytes; production free 79194210304 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [2, 34, 35, 36, 37, 46, 56, 61], 'repair_running': True, 'failed_sources': [2, 34, 35, 36, 37, 46, 56, 61], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7174324224, 'unreserved_bytes': 3246965760, 'reserved_bytes': 3121937408, 'active_reservations': 4, 'workers_resident_bytes': 536756224, 'workers_cpu_seconds': 4754.07446, 'memory_yields': 0, 'operations': {'B:row-18:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 763665920, 'resident_bytes': 161030144, 'peak_resident_bytes': 161030144, 'cpu_seconds': 1064.97, 'pid': 980091, 'virtual_bytes': 172085248, 'processes': 1, 'memory_allowance_bytes': 763665920, 'elapsed_seconds': 1231.956}, 'B:row-59:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 784730112, 'resident_bytes': 175443968, 'peak_resident_bytes': 196374528, 'cpu_seconds': 841.08, 'pid': 981550, 'virtual_bytes': 186703872, 'processes': 1, 'memory_allowance_bytes': 784730112, 'elapsed_seconds': 1134.069}, 'B:row-47:08efd2b95780b983787e4f9eee285b28cf64f59541f6ad2c92db9d21ae9f61c8': {'allowance_bytes': 784407552, 'resident_bytes': 34992128, 'peak_resident_bytes': 34992128, 'cpu_seconds': 64.3, 'pid': 994269, 'virtual_bytes': 44400640, 'process
Measured process resources: {'process_cpu_seconds': 4862.314, 'parent_cpu_seconds': 107.1, 'process_cpu_equivalents': 3.831, 'process_resident_bytes': 667213824, 'parent_resident_bytes': 130441216, 'workers_resident_bytes': 536772608, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7175307264, 'unreserved_bytes': 0, 'reserved_bytes': 6906773504, 'active_reservations': 5, 'workers_resident_bytes': 536772608, 'workers_cpu_seconds': 4755.21446, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-18 | 18 CMS Medicare Part D prescribers | address-2019/part-007.jsonl.gz | stream native structure | 95174656/? decoded bytes | 3s ago | 161030144 / 763665920 bytes |
| B-54 | 59 FHWA National Highway System | 2025.08.08-0191000.zip.sidecar.json | native profile | 1938/6958 assets | 12s ago | 175443968 / 784730112 bytes |
| B-04 | 47 ACS 5-year county tables |  | native tables, fields and coverage | ?/?  | 68s ago | 34992128 / 784407552 bytes |
| B-09 | 29 CMS Provider of Services file | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-a3f3fd28ff34/integration-8ad4a1594b15-5b06a34eed36/files/snapshots/first-2025-12/row_29/iQIES HHA_HOSPICE_ASC_data Q2 2024.csv.sidecar.json | metadata profile | 800/991 assets | 0s ago | 165306368 / 789133824 bytes |

## Issues and next actions

- **census-0003**: RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type.txt.sidecar.json; Native structure for acquired remote object la.data.64.County.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.data.64.County.txt.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0004**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est17all.txt at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0006**: RuntimeError: Native structure for acquired remote object 2017_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2017_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2018_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2018_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2019_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2019_qtrly_by_area.zip.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0007**: RuntimeError: CAINC35.zip#CAINC35_AZ_1969_2022.csv: ValueError: Native delimited row 370 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; CAINC35.zip#CAINC35_CT_1969_2022.csv: ValueError: Native delimited row 209 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; CAINC35.zip#CAINC35_DC_1969_2022.csv: ValueError: Native delimited row 48 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0008**: RuntimeError: ReaderUnavailable: A native 0-20261105 reader or exact retained schema is still required for climdiv-pcpncy-v1.0.0-20261105 at substancenet_census_inventory.py:1560 (profile_source) \| affected evidence: snapshots/first-2025-12/row_61/climdiv-pcpncy-v1.0.0-20261105; ReaderUnavailable: A native 0-20261105 reader or exact retained schema is still required for climdiv-tmaxcy-v1.0.0-20261105 at substancenet_census_inventory.py:1560 (profile_source) \| affected evidence: snapshots/first-2025-12/row_61/climdiv-tmaxcy-v1.0.0-20261105; ReaderUnavailable: A native 0-20261105 reader or exact retained schema is still required for climdiv-tmincy-v1.0.0-20261105 at substancenet_census_inventory.py:1560 (profile_source) \| affected evidence: snapshots/first-2025-12/row_61/climdiv-tmincy-v1.0.0-20261105 at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0009**: RuntimeError: Native structure for acquired remote object CC-EST2020-ALLDATA.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first-2025-12/row_02/CC-EST2020-ALLDATA.csv.sidecar.json; Native structure for acquired remote object CC-EST2020-ALLDATA6.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first-2025-12/row_02/CC-EST2020-ALLDATA6.csv.sidecar.json; PEP_2015_PEPAGESEX.zip#PEP_2015_PEPAGESEX.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPAGESEX.zip at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0011**: RuntimeError: Native structure for acquired remote object first-2025-12-cms-qies-2025-01-01-api-pages.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_29/manifest.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0012**: RuntimeError: Native structure for acquired remote object al_od_aux_JT00_2021.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2021.csv.gz.sidecar.json; Native structure for acquired remote object al_od_aux_JT00_2022.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2022.csv.gz.sidecar.json; Native structure for acquired remote object al_od_aux_JT00_2023.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2023.csv.gz.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0013**: No measurable worker progress during metadata profile for 2012-2016/wy/0109/receipt.json Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0014**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-readme.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-to-climdivs.txt at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0015**: RuntimeError: AK-2021.zip#database_dump.sql: ReaderUnavailable: Archive member database_dump.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip; AK-2021.zip#postgres_load.sql: ReaderUnavailable: Archive member postgres_load.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip; AK-2021.zip#postgres_setup.sql: ReaderUnavailable: Archive member postgres_setup.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0016**: RuntimeError: CAINC35.zip#CAINC35_MDIV_1969_2022.csv: ValueError: Native delimited row 715 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:189 (text_profile) \| affected evidence: snapshots/first-2025-12/row_36/itable/documentation/apps-robots.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:189 (text_profile) \| affected evidence: snapshots/first-2025-12/row_36/itable/documentation/www-robots.txt at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.

## Live owner controls

Requested revision: 11e302dcef6e94e0fbe69f229a4497d04eb6804be23d25108328be8e695af8aa.
Applied revision: 11e302dcef6e94e0fbe69f229a4497d04eb6804be23d25108328be8e695af8aa.
Open questions: Q-046, Q-047, Q-048.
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
| 2 | Census county population estimates | Complete with limitations | failed | done | pending | 1352 | 1896 | RuntimeError: Native structure for acquired remote object CC-EST2020-ALLDATA.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first-2025-12/row_02/CC-EST2020-ALLDATA.csv.sidecar.json; Native structure for acquired remote object CC-EST2020-ALLDATA6.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first |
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
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Reading native evidence: 95,174,656 decoded bytes |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | profiled | done | done | 237 | 2369 | Native evidence complete; shared analysis pending. |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 97 | Native evidence complete; shared analysis pending. |
| 28 | HRSA health center sites | Complete with limitations | profiled | done | done | 34 | 253 | Native evidence complete; shared analysis pending. |
| 29 | CMS Provider of Services file | Complete with limitations | running | done | pending | 991 | 1416 | Row 29: extracting retained schemas and field documentation |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | profiled | done | done | 85 | 63 | Native evidence complete; shared analysis pending. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | failed | done | pending | 79 | 53 | RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | failed | done | pending | 1147 | 137 | RuntimeError: Native structure for acquired remote object 2017_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2017_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2018_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first- |
| 36 | BEA county personal income | Complete with limitations | failed | done | pending | 220 | 226 | RuntimeError: CAINC35.zip#CAINC35_MDIV_1969_2022.csv: ValueError: Native delimited row 715 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:189 (text_profile) \| affected evidence: snapshots/first-2025-12/row_36/itable/documentation/apps-robots.txt; ReaderUnavailable: Text requires its retained fixed-width/nati |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | failed | done | pending | 63 | 131 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requ |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 117 | Native evidence complete; shared analysis pending. |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 83 | Native evidence complete; shared analysis pending. |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 183 | Native evidence complete; shared analysis pending. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 34 | Native evidence complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 111 | Native evidence complete; shared analysis pending. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | profiled | done | done | 511 | 21714 | Native evidence complete; shared analysis pending. |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 549 | Native evidence complete; shared analysis pending. |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 87 | Native evidence complete; shared analysis pending. |
| 46 | FBI Crime Data Explorer | Complete with limitations | failed | done | pending | 1955 | 601 | RuntimeError: AK-2021.zip#database_dump.sql: ReaderUnavailable: Archive member database_dump.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip; AK-2021.zip#postgres_load.sql: ReaderUnavailable: Archive member postgres_load.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip; AK-2021.zip#postgres_setup.sql: ReaderUnavailable: Archive member postgres_setup.sql |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Switching this source to its checked correction; completed artifact receipts are preserved. |
| 48 | CDC Social Vulnerability Index | Complete with limitations | profiled | done | done | 437 | 636 | Native evidence complete; shared analysis pending. |
| 49 | USDA rural-urban continuum codes | Complete | profiled | done | done | 11 | 49 | Native evidence complete; shared analysis pending. |
| 50 | FCC broadband data | Complete with limitations | profiled | done | done | 36 | 1722 | Native evidence complete; shared analysis pending. |
| 51 | MIT Election Lab county presidential returns | Complete | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 52 | Joint Economic Committee social capital index | Complete | profiled | done | done | 6 | 515 | Native evidence complete; shared analysis pending. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | profiled | done | done | 10 | 62 | Native evidence complete; shared analysis pending. |
| 54 | Census county adjacency file | Complete | profiled | done | done | 15 | 23 | Native evidence complete; shared analysis pending. |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Native evidence complete; shared analysis pending. |
| 56 | LEHD origin-destination files | Complete with limitations | failed | done | pending | 18440 | 75 | RuntimeError: Native structure for acquired remote object al_od_aux_JT00_2021.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2021.csv.gz.sidecar.json; Native structure for acquired remote object al_od_aux_JT00_2022.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snap |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 797 | Native evidence complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 308 | Native evidence complete; shared analysis pending. |
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Row 59: native evidence complete for 1,938/6,958 assets; examined 3,875 |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | failed | done | pending | 27 | 45 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-readme.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-to-climdivs.txt at substancene |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 85fe1d0933ba9b120afcc7f019e5efac972106a9 at 2026-12-13T02:26:05.737163+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 239033617 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 106. Run estimate: USD 1.1073. Cumulative project estimate: USD 605.7861.
