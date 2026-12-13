# SubstanceNet census progress

Updated (UTC): 2026-12-13T02:40:24.583322+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261213T020306Z-census-4a16f176.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 45/54.
Artifacts inventoried: 66605/66605.
Tables described: 41065; schemas: 3023; field definitions: 53814; finished stages: 1/6.
Artifact evidence: 35792/66605 applicable artifacts; products 3215/21373; unfinished artifacts 30813; unfinished products 18158.
Failed: 1; blocked: 0; pending: 46; limited: 0.

Current activity: native tables, fields and coverage: 8 sources active; 0 queued; 1 unresolved failures. Agent reviewing rows 37, 47, 56.
Stop reason: none
Repair supervisor: **repairing**; packets 24/unlimited; model calls 360/unlimited. Census repair: api start
Last useful progress (UTC): 2026-12-13T02:40:23.490716+00:00
Workers: 8/8. Requested 8; effective CPUs 4.0 (no worker cap); available RAM 6542008320 bytes; unreserved working RAM 892734976 bytes; production free 71573045248 bytes.

Worker queue: {'mode': 'event-driven', 'queued_sources': 0, 'repair_targets': [37, 47, 56], 'repair_running': True, 'failed_sources': [37], 'restarting_sources': [], 'stall_diagnosis_seconds': 300.0, 'memory_waiting_sources': [], 'memory': {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6550732800, 'unreserved_bytes': 114988544, 'reserved_bytes': 6319012352, 'active_reservations': 8, 'workers_resident_bytes': 1225445376, 'workers_cpu_seconds': 7900.403893000001, 'memory_yields': 0, 'operations': {'B:row-18:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 763665920, 'resident_bytes': 161394688, 'peak_resident_bytes': 161394688, 'cpu_seconds': 1657.0, 'pid': 980091, 'virtual_bytes': 173408256, 'processes': 1, 'memory_allowance_bytes': 763665920, 'elapsed_seconds': 2085.656}, 'B:row-59:43e4192b169bd5d5be7af5c812fa552c6868cb4c69458f1cfa6994e7e70fb3f5': {'allowance_bytes': 784730112, 'resident_bytes': 179146752, 'peak_resident_bytes': 196374528, 'cpu_seconds': 1356.35, 'pid': 981550, 'virtual_bytes': 191324160, 'processes': 1, 'memory_allowance_bytes': 784730112, 'elapsed_seconds': 1988.039}, 'B:row-47:08efd2b95780b983787e4f9eee285b28cf64f59541f6ad2c92db9d21ae9f61c8': {'allowance_bytes': 784407552, 'resident_bytes': 170340352, 'peak_resident_bytes': 170340352, 'cpu_seconds': 541.85, 'pid': 994269, 'virtual_bytes': 182034432, 'processes': 1, 'memory_allowance_bytes': 
Measured process resources: {'process_cpu_seconds': 8093.644, 'parent_cpu_seconds': 192.97, 'process_cpu_equivalents': 4.071, 'process_resident_bytes': 1365979136, 'parent_resident_bytes': 140533760, 'workers_resident_bytes': 1225445376, 'effective_cpu_count': 4.0, 'scope': 'supervisor and observed owned process trees; repair tools share reserved memory admission'}

Memory management: source and analysis processes exit after durable writes; catalogs remain on disk. {'mode': 'isolated processes with disk-backed evidence', 'headroom_bytes': 805306368, 'repair_reserve_bytes': 536870912, 'available_bytes': 6441218048, 'unreserved_bytes': 5473792, 'reserved_bytes': 6319012352, 'active_reservations': 8, 'workers_resident_bytes': 1225445376, 'workers_cpu_seconds': 7900.673893000001, 'memory_yields': 0}

Runtime catalog cleanup: {'state': 'deferred', 'reason': 'Runtime catalog cleanup follows completed work and confirmed publication.'}

## Active workers

| Worker | Source | Artifact | Operation | Progress | Last progress | RAM used / reserved |
|---|---|---|---|---|---|---|
| B-18 | 18 CMS Medicare Part D prescribers | address-2019/part-008.jsonl.gz | stream native structure | 48635904/? decoded bytes | 1s ago | 161394688 / 763665920 bytes |
| B-54 | 59 FHWA National Highway System | 2025.08.08-0273600.zip | native profile | 2351/6958 assets | 11s ago | 179146752 / 784730112 bytes |
| B-04 | 47 ACS 5-year county tables | 2012-2016/wy/0109/receipt.json | metadata profile | 19100/21675 assets | 563s ago | 170340352 / 784407552 bytes |
| B-14 | 46 FBI Crime Data Explorer | NC-2022/checks.json | native profile | 925/1955 assets | 16s ago | 169472000 / 793615872 bytes |
| B-12 | 56 LEHD origin-destination files | wide/wy_od_aux_JT05_2017/checks.json | metadata profile | 18000/18440 assets | 309s ago | 172101632 / 797907968 bytes |
| B-15 | 35 BLS Quarterly Census of Employment and Wages | 2017-part-03700-checks.json | native profile | 150/1147 assets | 172s ago | 171180032 / 793169408 bytes |
| B-24 | 2 Census county population estimates | supplement-workbook-dictionaries.json | native profile | 1342/1352 assets | 25s ago | 166744064 / 798902272 bytes |
| B-27 | 34 BLS Local Area Unemployment Statistics |  | native tables, fields and coverage | ?/?  | 0s ago | 35065856 / 802613248 bytes |

## Issues and next actions

- **census-0003**: RuntimeError: Native structure for acquired remote object la.area.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area.txt.sidecar.json; Native structure for acquired remote object la.area_type.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.area_type.txt.sidecar.json; Native structure for acquired remote object la.data.64.County.txt is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_34/manifest.json, snapshots/first-2025-12/row_34/la.data.64.County.txt.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Rows 34 and 35 remain pending. Row 34 needs read-only access to the retained LAUS originals in Drive, or exact native headers tied to the manifest objects; the published variables file documents four measures, not the original table schemas. Row 35 needs read-only access to the retained QCEW ZIPs in Drive, or complete per-archive member inventories and verified header mappings. The local 2023 ZIP does not establish the contents of the other years, and the retained checks contain member counts and samples, not complete inventories. No code changed and no focused test ran because the available evidence does not support a verified reader correction.
- **census-0004**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est17all.txt at substancenet_execution_census.py:1286 (source_worker) Next: OPENAI_API_KEY must contain an OpenAI API key; update the private credential file and the agent will retry.
- **census-0006**: RuntimeError: Native structure for acquired remote object 2017_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2017_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2018_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2018_qtrly_by_area.zip.sidecar.json; Native structure for acquired remote object 2019_qtrly_by_area.zip is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_35/manifest.json, snapshots/first-2025-12/row_35/2019_qtrly_by_area.zip.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Rows 34 and 35 remain pending. Row 34 needs read-only access to the retained LAUS originals in Drive, or exact native headers tied to the manifest objects; the published variables file documents four measures, not the original table schemas. Row 35 needs read-only access to the retained QCEW ZIPs in Drive, or complete per-archive member inventories and verified header mappings. The local 2023 ZIP does not establish the contents of the other years, and the retained checks contain member counts and samples, not complete inventories. No code changed and no focused test ran because the available evidence does not support a verified reader correction.
- **census-0009**: RuntimeError: Native structure for acquired remote object CC-EST2020-ALLDATA.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first-2025-12/row_02/CC-EST2020-ALLDATA.csv.sidecar.json; Native structure for acquired remote object CC-EST2020-ALLDATA6.csv is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_02/manifest.json, snapshots/first-2025-12/row_02/CC-EST2020-ALLDATA6.csv.sidecar.json; PEP_2015_PEPAGESEX.zip#PEP_2015_PEPAGESEX.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPAGESEX.zip at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0012**: RuntimeError: Native structure for acquired remote object al_od_aux_JT00_2021.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2021.csv.gz.sidecar.json; Native structure for acquired remote object al_od_aux_JT00_2022.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2022.csv.gz.sidecar.json; Native structure for acquired remote object al_od_aux_JT00_2023.csv.gz is not linked to a retained reader/schema or confirmed local copy \| affected evidence: snapshots/first-2025-12/row_56/manifest.json, snapshots/first-2025-12/row_56/al_od_aux_JT00_2023.csv.gz.sidecar.json at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0015**: RuntimeError: AK-2021.zip#database_dump.sql: ReaderUnavailable: Archive member database_dump.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip; AK-2021.zip#postgres_load.sql: ReaderUnavailable: Archive member postgres_load.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip; AK-2021.zip#postgres_setup.sql: ReaderUnavailable: Archive member postgres_setup.sql requires its retained native schema or a sql reader \| affected evidence: snapshots/first-2025-12/row_46/AK-2021.zip at substancenet_execution_census.py:1286 (source_worker) Next: Independent verified corrections are ready; this source remains queued for bounded repair continuation.
- **census-0017**: RuntimeError: PEP_2015_PEPAGESEX.zip#aff_download_readme_ann.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPAGESEX.zip; PEP_2015_PEPANNCHG.ST05.zip#PEP_2015_PEPANNCHG.ST05_metadata.csv: ValueError: Native delimited row 6 has 3 fields; header has 2 \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPANNCHG.ST05.zip; PEP_2015_PEPANNCHG.ST05.zip#PEP_2015_PEPANNCHG.ST05.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPANNCHG.ST05.zip at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0018**: RuntimeError: PEP_2015_PEPANNRES.zip#PEP_2015_PEPANNRES.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPANNRES.zip; PEP_2015_PEPANNRES.zip#aff_download_readme_ann.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPANNRES.zip; PEP_2015_PEPCUMCHG.ST05.zip#PEP_2015_PEPCUMCHG.ST05_metadata.csv: ValueError: Native delimited row 6 has 3 fields; header has 2 \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPCUMCHG.ST05.zip at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0019**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:187 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est17all.txt at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0020**: No measurable worker progress during metadata profile for 2012-2016/wy/0109/receipt.json Next: Agent diagnosis requested; this worker retains its current code and independent work continues.
- **census-0021**: RuntimeError: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar#access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/attachment-robots.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar; private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar#access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/download_probe.py: ReaderUnavailable: Archive member access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/download_probe.py requires its retained native schema or a py reader \| affected evidence: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar; private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar#access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/probe.py: ReaderUnavailable: Archive member access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/probe.py requires its retained native schema or a py reader \| affected evidence: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0022**: RuntimeError: PEP_2016_PEPAGESEX.zip#PEP_2016_PEPAGESEX.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2016_PEPAGESEX.zip; PEP_2016_PEPAGESEX.zip#aff_download_readme_ann.txt: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established \| affected evidence: snapshots/first-2025-12/row_02/PEP_2016_PEPAGESEX.zip; PEP_2016_PEPANNCHG.ST05.zip#PEP_2016_PEPANNCHG.ST05_metadata.csv: ValueError: Native delimited row 6 has 3 fields; header has 2 \| affected evidence: snapshots/first-2025-12/row_02/PEP_2016_PEPANNCHG.ST05.zip at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0023**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:190 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est15all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:190 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est16all.txt; ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:190 (text_profile) \| affected evidence: snapshots/first-2025-12/row_37/est17all.txt at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0024**: RuntimeError: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar#access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/validate.py: ReaderUnavailable: Archive member access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/validate.py requires its retained native schema or a py reader \| affected evidence: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar; ReaderUnavailable: A native unknown reader or exact retained schema is still required for private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/index at substancenet_census_inventory.py:1657 (profile_source) \| affected evidence: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/index; ReaderUnavailable: A native patch reader or exact retained schema is still required for private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/staged.patch at substancenet_census_inventory.py:1657 (profile_source) \| affected evidence: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/staged.patch at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0025**: RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:199 (text_profile) \| affected evidence: private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-37/est25all.txt at substancenet_execution_census.py:1286 (source_worker) Next: Queued for agent diagnosis during execution; independent work continues.
- **census-0026**: No measurable worker progress during metadata profile for wide/wy_od_aux_JT05_2017/checks.json Next: Agent diagnosis requested; this worker retains its current code and independent work continues.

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
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 1999 | Row 2: native evidence complete for 1,342/1,352 assets; examined 1,350 |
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
| 18 | CMS Medicare Part D prescribers | Complete with limitations | running | done | pending | 150 | 0 | Reading native evidence: 48,635,904 decoded bytes |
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
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | running | done | pending | 79 | 81 | RuntimeError: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar#access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/validate.py: ReaderUnavailable: Archive member access_test/row_34/research_20261204T135333Z-0ab42e79_08a83762ceb4/validate.py requires its retained native schema or a py reader \| affected evidence: private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/files.tar; Reade |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | running | done | pending | 1147 | 137 | Row 35: native evidence complete for 150/1,147 assets; examined 150 |
| 36 | BEA county personal income | Complete with limitations | profiled | done | done | 220 | 226 | Native evidence complete; shared analysis pending. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | failed | done | pending | 63 | 163 | RuntimeError: ReaderUnavailable: Text requires its retained fixed-width/native layout; no delimited header was established at substancenet_census_readers.py:199 (text_profile) \| affected evidence: private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-37/est25all.txt at substancenet_execution_census.py:1286 (source_worker) |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 117 | Native evidence complete; shared analysis pending. |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 83 | Native evidence complete; shared analysis pending. |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 183 | Native evidence complete; shared analysis pending. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 34 | Native evidence complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 111 | Native evidence complete; shared analysis pending. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | profiled | done | done | 511 | 21714 | Native evidence complete; shared analysis pending. |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 549 | Native evidence complete; shared analysis pending. |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 87 | Native evidence complete; shared analysis pending. |
| 46 | FBI Crime Data Explorer | Complete with limitations | running | done | pending | 1955 | 601 | Row 46: native evidence complete for 925/1,955 assets; examined 925 |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Row 47: extracting retained schemas and field documentation |
| 48 | CDC Social Vulnerability Index | Complete with limitations | profiled | done | done | 437 | 636 | Native evidence complete; shared analysis pending. |
| 49 | USDA rural-urban continuum codes | Complete | profiled | done | done | 11 | 49 | Native evidence complete; shared analysis pending. |
| 50 | FCC broadband data | Complete with limitations | profiled | done | done | 36 | 1722 | Native evidence complete; shared analysis pending. |
| 51 | MIT Election Lab county presidential returns | Complete | profiled | done | done | 9 | 30 | Native evidence complete; shared analysis pending. |
| 52 | Joint Economic Committee social capital index | Complete | profiled | done | done | 6 | 515 | Native evidence complete; shared analysis pending. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | profiled | done | done | 10 | 62 | Native evidence complete; shared analysis pending. |
| 54 | Census county adjacency file | Complete | profiled | done | done | 15 | 23 | Native evidence complete; shared analysis pending. |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Native evidence complete; shared analysis pending. |
| 56 | LEHD origin-destination files | Complete with limitations | running | done | pending | 18440 | 75 | Row 56: extracting retained schemas and field documentation |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 797 | Native evidence complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 308 | Native evidence complete; shared analysis pending. |
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Row 59: native evidence complete for 2,351/6,958 assets; examined 4,700 |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | profiled | done | done | 27 | 48 | Native evidence complete; shared analysis pending. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: ea4e47608c873149de83940011b3162daf692c60 at 2026-12-13T02:40:23.228097+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance: no total cutoff. Reported profile reads: 572551004 bytes.
Representation measurement allowance: {'mode': 'finite allowance will be derived from all source/schema/format/grain groups at the metadata checkpoint', 'requested_bytes': 0, 'requested_seconds': 0, 'requested_samples': 0, 'zero_means': 'automatic workload-derived allowance'}
Routine census model calls: 0; repair model calls: 360. Run estimate: USD 4.4618. Cumulative project estimate: USD 609.1405.
