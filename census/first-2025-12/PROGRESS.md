# SubstanceNet census progress

Updated (UTC): 2026-12-12T18:44:47.516393+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261212T184143Z-census-1f19819f.

Sources fully assessed: **0/55**. Inventoried: 55/55. Data-bearing sources profiled: 35/54.
Artifacts inventoried: 66605/66605.
Tables described: 2729; schemas: 125; field definitions: 7264; finished stages: 1/6.
Failed: 4; blocked: 0; pending: 47; limited: 0.

Current activity: Starting native tables, fields and coverage for 55 sources.
Stop reason: none
Repair supervisor: **available**; packets 0/3; model calls 0/40. Census reader failures can receive a bounded agent repair after source workers finish.
Last useful progress (UTC): 2026-12-12T18:44:44.214640+00:00
Workers: 4/4. Requested 8; CPU limit 4; RAM admission 13; available RAM 6302101504 bytes; production free 137645080576 bytes.

## Active workers

| Worker | Source | Artifact | Operation | Progress |
|---|---|---|---|---|
| B-03 | 56 LEHD origin-destination files | wy_od_main_JT05_2017.csv.gz.sidecar.json | profile complete | 18440/18440 assets |
| B-06 | 59 FHWA National Highway System | 2025.08.08-0256000.zip.sidecar.json | native profile | 4525/6958 assets |
| B-17 | 46 FBI Crime Data Explorer | arrest-2024/asr-m12-2024.txt/00000118-00046967/arrest-native-wide.parquet | native profile | 1825/1955 assets |
| B-18 | 47 ACS 5-year county tables | 2012-2016/ak/0067/receipt.json | metadata profile | 200/21675 assets |

## Issues and next actions

- **census-0001**: RuntimeError: ValueError: Delimited row 182 has 1 fields; header has 13 at substancenet_census_inventory.py:923 (_text_table) \| affected evidence: snapshots/first-2025-12/row_01/ct_cou_to_cousub_crosswalk.txt at substancenet_execution_census.py:789 (source_worker) Next: The repair supervisor will assess this failure after the current source pass; independent work continues.
- **census-0002**: RuntimeError: ValueError: Delimited row 2 has 55 fields; header has 56 at substancenet_census_inventory.py:923 (_text_table) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Delimited row 2 has 55 fields; header has 56 at substancenet_census_inventory.py:923 (_text_table) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:789 (source_worker) Next: The repair supervisor will assess this failure after the current source pass; independent work continues.
- **census-0003**: RuntimeError: ValueError: Native header contains duplicate field names; preserve positions and resolve before assigning identifiers at substancenet_census_inventory.py:941 (_text_table) \| affected evidence: snapshots/first-2025-12/row_54/county_adjacency2010.txt at substancenet_execution_census.py:789 (source_worker) Next: The repair supervisor will assess this failure after the current source pass; independent work continues.
- **census-0004**: RuntimeError: ValueError: Archive member row width differs from its header: PEP_2015_PEPANNCHG.ST05_metadata.csv:6 at substancenet_census_inventory.py:1133 (_archive_profile) \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPANNCHG.ST05.zip; ValueError: Archive member row width differs from its header: PEP_2015_PEPCUMCHG.ST05_metadata.csv:6 at substancenet_census_inventory.py:1133 (_archive_profile) \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPCUMCHG.ST05.zip; ValueError: Archive member row width differs from its header: PEP_2016_PEPANNCHG.ST05_metadata.csv:6 at substancenet_census_inventory.py:1133 (_archive_profile) \| affected evidence: snapshots/first-2025-12/row_02/PEP_2016_PEPANNCHG.ST05.zip at substancenet_execution_census.py:789 (source_worker) Next: The repair supervisor will assess this failure after the current source pass; independent work continues.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | failed | done | pending | 66 | 0 | RuntimeError: ValueError: Delimited row 182 has 1 fields; header has 13 at substancenet_census_inventory.py:923 (_text_table) \| affected evidence: snapshots/first-2025-12/row_01/ct_cou_to_cousub_crosswalk.txt at substancenet_execution_census.py:789 (source_worker) |
| 2 | Census county population estimates | Complete with limitations | failed | done | pending | 1352 | 0 | RuntimeError: ValueError: Archive member row width differs from its header: PEP_2015_PEPANNCHG.ST05_metadata.csv:6 at substancenet_census_inventory.py:1133 (_archive_profile) \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPANNCHG.ST05.zip; ValueError: Archive member row width differs from its header: PEP_2015_PEPCUMCHG.ST05_metadata.csv:6 at substancenet_census_inventory.py:1133 (_archive_profile) \| affected evidence: snapshots/first-2025-12/row_02/PEP_2015_PEPCUMCHG.ST05.zip;  |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 35 | Native profile complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 97 | Native profile complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | profiled | done | done | 424 | 73 | Native profile complete; shared analysis pending. |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 12 | Native profile complete; shared analysis pending. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | profiled | done | done | 9 | 30 | Native profile complete; shared analysis pending. |
| 8 | HIDTA county designations | Complete with limitations | profiled | done | done | 43 | 0 | Native profile complete; shared analysis pending. |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | profiled | done | done | 2275 | 0 | Native profile complete; shared analysis pending. |
| 10 | CDC provisional county overdose counts | Complete with limitations | profiled | done | done | 9 | 0 | Native profile complete; shared analysis pending. |
| 11 | NCHS model-based county overdose rates | Complete with limitations | profiled | done | done | 46 | 0 | Native profile complete; shared analysis pending. |
| 12 | CDC provisional overdose counts by drug class | Complete | profiled | done | done | 10 | 0 | Native profile complete; shared analysis pending. |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | profiled | done | done | 15 | 0 | Native profile complete; shared analysis pending. |
| 14 | CDC opioid dispensing rates | Complete with limitations | profiled | done | done | 21 | 0 | Native profile complete; shared analysis pending. |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | profiled | done | done | 9 | 0 | Native profile complete; shared analysis pending. |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 0 | Native profile complete; shared analysis pending. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | profiled | done | done | 21 | 0 | Native profile complete; shared analysis pending. |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | profiled | done | done | 150 | 84 | Native profile complete; shared analysis pending. |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | inventoried | done | pending | 50 | 0 | Inventory complete. |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | inventoried | done | pending | 237 | 0 | Inventory complete. |
| 23 | CBP nationwide drug seizures | Complete | inventoried | done | pending | 19 | 0 | Inventory complete. |
| 24 | CDC AtlasPlus | Complete with limitations | inventoried | done | pending | 25 | 0 | Inventory complete. |
| 26 | CMS NPPES provider registry | Excluded from first version | inventoried | done | pending | 266 | 0 | Inventory complete. |
| 27 | HRSA shortage area designations | Complete with limitations | inventoried | done | pending | 101 | 0 | Inventory complete. |
| 28 | HRSA health center sites | Complete with limitations | failed | done | pending | 34 | 0 | RuntimeError: ValueError: Delimited row 2 has 55 fields; header has 56 at substancenet_census_inventory.py:923 (_text_table) \| affected evidence: snapshots/first-2025-12/row_28/2025-11-16-sites.csv.gz; ValueError: Delimited row 2 has 55 fields; header has 56 at substancenet_census_inventory.py:923 (_text_table) \| affected evidence: snapshots/first-2025-12/row_28/Health_Center_Service_Delivery_and_LookAlike_Sites.csv at substancenet_execution_census.py:789 (source_worker) |
| 29 | CMS Provider of Services file | Complete with limitations | profiled | done | done | 991 | 1402 | Native profile complete; shared analysis pending. |
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 35 | Native profile complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | profiled | done | done | 85 | 37 | Native profile complete; shared analysis pending. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | profiled | done | done | 79 | 24 | Native profile complete; shared analysis pending. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | profiled | done | done | 1147 | 130 | Native profile complete; shared analysis pending. |
| 36 | BEA county personal income | Complete with limitations | profiled | done | done | 220 | 91 | Native profile complete; shared analysis pending. |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | profiled | done | done | 63 | 4 | Native profile complete; shared analysis pending. |
| 38 | Census County Business Patterns | Complete | profiled | done | done | 148 | 0 | Native profile complete; shared analysis pending. |
| 39 | Census SNAP recipient estimates | Complete with limitations | profiled | done | done | 10 | 0 | Native profile complete; shared analysis pending. |
| 40 | HUD Fair Market Rents | Complete with limitations | profiled | done | done | 361 | 0 | Native profile complete; shared analysis pending. |
| 41 | FHFA House Price Index | Complete with limitations | profiled | done | done | 6 | 0 | Native profile complete; shared analysis pending. |
| 42 | Census Building Permits Survey | Complete with limitations | profiled | done | done | 40 | 0 | Native profile complete; shared analysis pending. |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | profiled | done | done | 511 | 4940 | Native profile complete; shared analysis pending. |
| 44 | HUD Point-in-Time counts | Complete with limitations | profiled | done | done | 7007 | 0 | Native profile complete; shared analysis pending. |
| 45 | Eviction Lab | Complete with limitations | profiled | done | done | 40 | 2 | Native profile complete; shared analysis pending. |
| 46 | FBI Crime Data Explorer | Complete with limitations | running | done | pending | 1955 | 0 | Row 46: profiled or described 1,825/1,955 assets |
| 47 | ACS 5-year county tables | Complete with limitations | running | done | pending | 21675 | 0 | Row 47: extracting retained schemas and field documentation |
| 48 | CDC Social Vulnerability Index | Complete with limitations | inventoried | done | pending | 437 | 0 | Inventory complete. |
| 49 | USDA rural-urban continuum codes | Complete | inventoried | done | pending | 11 | 0 | Inventory complete. |
| 50 | FCC broadband data | Complete with limitations | inventoried | done | pending | 36 | 0 | Inventory complete. |
| 51 | MIT Election Lab county presidential returns | Complete | inventoried | done | pending | 9 | 0 | Inventory complete. |
| 52 | Joint Economic Committee social capital index | Complete | inventoried | done | pending | 6 | 0 | Inventory complete. |
| 53 | Opportunity Insights Social Capital Atlas | Complete | inventoried | done | pending | 10 | 0 | Inventory complete. |
| 54 | Census county adjacency file | Complete | failed | done | pending | 15 | 0 | RuntimeError: ValueError: Native header contains duplicate field names; preserve positions and resolve before assigning identifiers at substancenet_census_inventory.py:941 (_text_table) \| affected evidence: snapshots/first-2025-12/row_54/county_adjacency2010.txt at substancenet_execution_census.py:789 (source_worker) |
| 55 | ACS county-to-county commuting flows | Complete | profiled | done | done | 29 | 41 | Native profile complete; shared analysis pending. |
| 56 | LEHD origin-destination files | Complete with limitations | running | done | pending | 18440 | 0 | Row 56: 18,440 assets described; 3,896 tables, 1 distinct schemas |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 193 | Native profile complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | profiled | done | done | 845 | 31 | Native profile complete; shared analysis pending. |
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Row 59: profiled or described 4,525/6,958 assets |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | profiled | done | done | 27 | 3 | Native profile complete; shared analysis pending. |

## Publication and resources

Current publication state: published.
Last confirmed remote checkpoint before this report: 392685886fa7c38a2f2904797ed6e7fbd60c7cef at 2026-12-12T18:44:41.373634+00:00.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: none.
Git authentication route: environment_credential_askpass; environment source: SUBSTANCENET_RELEASE_TOKEN; push preflight: passed.
Profile allowance reserved: 4294967244/4294967296 bytes. Reported profile reads: 3886879922 bytes.
Routine census model calls: 0; repair model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 603.7719.
