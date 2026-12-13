# SubstanceNet census progress

Updated (UTC): 2026-12-13T02:21:54.682698+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T020306Z-census-4a16f176.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 39/54.
Artifacts inventoried: 66605/66605.
Tables described: 21881; schemas: 2902; field definitions: 52914; finished stages: 1/6.
Artifact evidence: 36633/66605 applicable artifacts; products 3075/21376; unfinished artifacts 29972; unfinished products 18301.
Failed: 11; blocked: 0; pending: 40; limited: 0.

Current activity: native tables, fields and coverage: 4 sources active; 0 queued; 11 unresolved failures. Agent reviewing rows 2, 5, 28, 29, 33, 34, 35, 36, 37, 47, 56.
Stop reason: none
Repair supervisor: **checking**; packets 3/unlimited; model calls 21/unlimited. Checking the worker correction against its focused reproduction.
Last useful progress (UTC): 2026-12-13T02:21:54.441816+00:00
Workers: 4/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 7024689152 bytes; unreserved working RAM 3251488256 bytes; production free 79662465024 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [2, 5, 28, 29, 33, 34, 35, 36, 37, 47, 56], 'repair_running': True, 'failed_sources': [2, 5, 28, 29, 33, 34, 35, 36, 37, 56, 61], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7038595072, 'unreserved_bytes': 3258082816, 'reserved_bytes': 3113720320, 'active_reservations': 4, 'workers_resident_bytes': 675385344, 'workers_cpu_seconds': 3918.935566, 'memory_yields': 0, 'operations': {'B:row-18:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 763665920, 'resident_bytes': 161030144, 'peak_resident_bytes': 161030144, 'cpu_seconds': 821.2, 'pid': 980091, 'virtual_bytes': 172085248, 'processes': 1, 'memory_allowance_bytes': 763665920, 'elapsed_seconds': 975.889}, 'B:row-46:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 783579648, 'resident_bytes': 170790912, 'peak_resident_bytes': 170790912, 'cpu_seconds': 688.49, 'pid': 980498, 'virtual_bytes': 182247424, 'processes': 1, 'memory_allowance_bytes': 783579648, 'elapsed_seconds': 957.001}, 'B:row-47:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 781744640, 'resident_bytes': 170201088, 'peak_resident_bytes': 173826048, 'cpu_seconds': 599.15, 'pid': 980637, 'virtual_byt
Measured process resources: {'process_cpu_seconds': 4001.556, 'parent_cpu_seconds': 81.88, 'process_cpu_equivalents': 3.617, 'process_resident_bytes': 802140160, 'parent_resident_bytes': 126754816, 'workers_resident_bytes': 675385344, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 7028412416, 'unreserved_bytes': 3247900160, 'reserved_bytes': 3113720320, 'active_reservations': 4, 'workers_resident_bytes': 675385344, 'workers_cpu_seconds': 3919.675566, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-18 | 18 CMS Medicare Part D prescribers | address-2019/part-007.jsonl.gz | stream native structure | 73375744/? decoded bytes | 0s ago | 161030144 / 763665920 bytes |
| B-41 | 46 FBI Crime Data Explorer | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f6cf5-ef9540453a0a/integration-fixture/snapshots/first-2025-12/row_46/VT-2021/suspected-drugs-wide-00001.parquet | native profile | 1527/1955 assets | 166s ago | 170790912 / 783579648 bytes |
| B-42 | 47 ACS 5-year county tables | 2012-2016/wy/0109/receipt.json | metadata profile | 19100/21675 assets | 387s ago | 170201088 / 781744640 bytes |
| B-54 | 59 FHWA National Highway System | 2025.08.08-0138600.zip | native profile | 1676/6958 assets | 6s ago | 173363200 / 784730112 bytes |

## Issues and next actions

- **census-0001**: RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0002**: RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2015-csv.zip at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0003**: RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type.txt.sidecar.json; Native structure for acquired remote object la.data.64.County.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.data.64.County.txt.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0004**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est17all.txt at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0005**: RuntimeError: CoC_GIS_National_Boundary_2023.zip#CoC_GIS_National_Boundary_2023/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 49 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023.zip; CoC_GIS_National_Boundary_2024.zip#CoC_GIS_National_Boundary_2024/CoC_GIS_National_Boundary/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2024.zip; CoC_GIS_National_Boundary_2025.zip#CoC_GIS_National_Boundary_2025/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 60 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2025.zip at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0006**: RuntimeError: Native structure for acquired remote object 2017_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2017_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2018_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2018_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2019_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2019_qtrly_by_area.zip.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0007**: RuntimeError: CAINC35.zip#CAINC35_AZ_1969_2022.csv: ValueError: Native delimited row 370 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; CAINC35.zip#CAINC35_CT_1969_2022.csv: ValueError: Native delimited row 209 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; CAINC35.zip#CAINC35_DC_1969_2022.csv: ValueError: Native delimited row 48 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0008**: RuntimeError: ReaderUnavailable: A native 0-20261105 reader or exact retained schema is still required for climdiv-pcpncy-v1.0.0-20261105 at substancenet_census_inventory.py:1560 (profile_source) \| affected evidence: snapshots/first-2025-12/row_61/climdiv-pcpncy-v1.0.0-20261105; ReaderUnavailable: A native 0-20261105 reader or exact retained schema is still required for climdiv-tmaxcy-v1.0.0-20261105 at substancenet_census_inventory.py:1560 (profile_source) \| affected evidence: snapshots/first-2025-12/row_61/climdiv-tmaxcy-v1.0.0-20261105; ReaderUnavailable: A native 0-20261105 reader or exact retained schema is still required for climdiv-tmincy-v1.0.0-20261105 at substancenet_census_inventory.py:1560 (profile_source) \| affected evidence: snapshots/first-2025-12/row_61/climdiv-tmincy-v1.0.0-20261105 at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0009**: RuntimeError: Native structure for acquired remote object CC-EST2020-ALLDATA.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first-2025-12/row_02/CC-EST2020-ALLDATA.csv.sidecar.json; Native structure for acquired remote object CC-EST2020-ALLDATA6.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first-2025-12/row_02/CC-EST2020-ALLDATA6.csv.sidecar.json; PEP_2015_PEPAGESEX.zip#PEP_2015_PEPAGESEX.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPAGESEX.zip at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0011**: RuntimeError: Native structure for acquired remote object first-2025-12-cms-qies-2025-01-01-api-pages.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_29/manifest.json at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0012**: RuntimeError: Native structure for acquired remote object al_od_aux_JT00_2021.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2021.csv.gz.sidecar.json; Native structure for acquired remote object al_od_aux_JT00_2022.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2022.csv.gz.sidecar.json; Native structure for acquired remote object al_od_aux_JT00_2023.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2023.csv.gz.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0013**: No measurable worker progress during metadata profile for 2012-2016/wy/0109/receipt.json Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0014**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-readme.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-to-climdivs.txt at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.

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
| 5 | HUD Continuum of Care boundary files | Complete with limitations | failed | done | pending | 424 | 129 | RuntimeError: CoC_GIS_National_Boundary_2023.zip#CoC_GIS_National_Boundary_2023/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File Geodatabase container requires its retained native schema or a container reader; 49 internal components are inventoried together \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023.zip; CoC_GIS_National_Boundary_2024.zip#CoC_GIS_National_Boundary_2024/CoC_GIS_National_Boundary/CoC_GIS_National_Boundary.gdb: ReaderUnavailable: File  |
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
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Reading native evidence: 73,375,744 decoded bytes |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | profiled | done | done | 50 | 17799 | Native evidence complete; shared analysis pending. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | profiled | done | done | 237 | 2369 | Native evidence complete; shared analysis pending. |
| 23 | CBP nationwide drug seizures | Complete | profiled | done | done | 19 | 23 | Native evidence complete; shared analysis pending. |
| 24 | CDC AtlasPlus | Complete with limitations | profiled | done | done | 25 | 81 | Native evidence complete; shared analysis pending. |
| 26 | CMS NPPES provider registry | Excluded from first version | profiled | done | done | 266 | 0 | Native evidence complete; shared analysis pending. |
| 27 | HRSA shortage area designations | Complete with limitations | profiled | done | done | 101 | 97 | Native evidence complete; shared analysis pending. |
| 28 | HRSA health center sites | Complete with limitations | failed | done | pending | 34 | 197 | RuntimeError: ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Native delimited row 2 has 55 fields; header has 56 at substancenet_census_readers.py:211 (text_profile) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:1286 (source_worker) |
| 29 | CMS Provider of Services file | Complete with limitations | failed | done | pending | 991 | 1416 | RuntimeError: Native structure for acquired remote object first-2025-12-cms-qies-2025-01-01-api-pages.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_29/manifest.json at substancenet_execution_census.py:1286 (source_worker) |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 313 | Native evidence complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | failed | done | pending | 85 | 37 | RuntimeError: sahie-2014-csv.zip#sahie_2014.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-csv.zip; sahie-2014-txt.zip#sahie_2014.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_33/sahie-2014-txt.zip; sahie-2015-csv.zip#sahie_2015.csv: ValueError: Native delimited row 5 has 2 fields; header has 1 \| |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | failed | done | pending | 79 | 53 | RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | failed | done | pending | 1147 | 137 | RuntimeError: Native structure for acquired remote object 2017_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2017_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2018_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first- |
| 36 | BEA county personal income | Complete with limitations | failed | done | pending | 220 | 226 | RuntimeError: CAINC35.zip#CAINC35_AZ_1969_2022.csv: ValueError: Native delimited row 370 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; CAINC35.zip#CAINC35_CT_1969_2022.csv: ValueError: Native delimited row 209 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/row_36/CAINC35.zip; CAINC35.zip#CAINC35_DC_1969_2022.csv: ValueError: Native delimited row 48 has 1 fields; header has 62 \| affected evidence: snapshots/first-2025-12/ |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | failed | done | pending | 63 | 131 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requ |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 117 | Native evidence complete; shared analysis pending. |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 83 | Native evidence complete; shared analysis pending. |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 183 | Native evidence complete; shared analysis pending. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 34 | Native evidence complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 111 | Native evidence complete; shared analysis pending. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | profiled | done | done | 511 | 21714 | Native evidence complete; shared analysis pending. |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 549 | Native evidence complete; shared analysis pending. |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 87 | Native evidence complete; shared analysis pending. |
| 46 | FBI Crime Data Explorer | Complete with limitations | running | done | pending | 1955 | 0 | Row 46: native evidence complete for 1,527/1,955 assets; examined 1,950 |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Row 47: extracting retained schemas and field documentation |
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
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Row 59: native evidence complete for 1,676/6,958 assets; examined 3,350 |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | failed | done | pending | 27 | 45 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-readme.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:188 (text_profile) \| affected evidence: snapshots/first-2025-12/row_61/county-to-climdivs.txt at substancene |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 70ad97696d4b62cb82e326df8006b35807f33957 at 2026-12-13T02:21:53.498447+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 78029288 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 21. Run estimate: USD 0.1681. Cumulative project estimate: USD 604.8468.
