# SubstanceNet census progress

Updated (UTC): 2026-12-12T17:41:06.593505+00:00
State: **running**. Stage: **B — native tables, fields and coverage**.
Snapshot: first-2025-12. Run: 20261212T173856Z-census-103aebb8.

Sources fully assessed: **0/55**. Inventoried: 54/55. Data-bearing sources profiled: 8/54.
Artifacts inventoried: 66539; total not yet fixed.
Tables described: 361; schemas: 37; field definitions: 516; finished stages: 0/6.
Failed: 2; blocked: 0; pending: 49; limited: 0.

Current activity: Starting native tables, fields and coverage for 54 sources.
Last useful progress (UTC): 2026-12-12T17:41:05.016845+00:00
Workers: 4/4. Requested 8; CPU limit 4; RAM admission 14; available RAM 6773620736 bytes; production free 137718484992 bytes.

## Active workers

| Worker | Source | Artifact | Operation | Progress |
|---|---|---|---|---|
| B-01 | 2 Census county population estimates | cc-est2023-syasex-37.long.csv.gz | native profile | 800/1352 assets |
| B-02 | 56 LEHD origin-destination files | private-production/production-jobs/e9ec1268e482f85d/20261210T013227Z-766e1203/20261210T013227Z-766e1203-4bd75f25bf72/row_56/nj_od_aux_JT05_2019.csv.gz.sidecar.json | metadata profile | 7700/18440 assets |
| B-04 | 58 ACS county-to-county migration flows | balance-2015-2019-issues.json | native profile | 75/845 assets |
| B-05 | 59 FHWA National Highway System |  | native tables, fields and coverage | ?/?  |

## Issues and next actions

- **census-0001**: RuntimeError: Production inventory: [Errno 13] Permission denied: '/mnt/substancenet_data/lost+found' \| affected evidence: /mnt/substancenet_data/lost+found at substancenet_execution_census.py:674 (source_worker) Next: Resume after correcting the recorded failure.
- **census-0002**: RuntimeError: Error: field larger than field limit (131072) at substancenet_census_inventory.py:880 (_text_table) \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023-features-0001.csv.gz; Error: field larger than field limit (131072) at substancenet_census_inventory.py:880 (_text_table) \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023-features-0101.csv.gz; Error: field larger than field limit (131072) at substancenet_census_inventory.py:880 (_text_table) \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023-features-0201.csv.gz at substancenet_execution_census.py:674 (source_worker) Next: Resume after correcting the recorded failure.

## Whole-source progress

| Row | Source | Collection state | Census state | Inventory | Profile | Artifacts | Fields | Current work / limitation |
|---:|---|---|---|---|---|---:|---:|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | failed | pending | pending | 0 | 0 | RuntimeError: Production inventory: [Errno 13] Permission denied: '/mnt/substancenet_data/lost+found' \| affected evidence: /mnt/substancenet_data/lost+found at substancenet_execution_census.py:674 (source_worker) |
| 2 | Census county population estimates | Complete with limitations | running | done | pending | 1352 | 0 | Row 2: profiled or described 800/1,352 assets |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | profiled | done | done | 34 | 35 | Native profile complete; shared analysis pending. |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | profiled | done | done | 118 | 97 | Native profile complete; shared analysis pending. |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | failed | done | pending | 424 | 0 | RuntimeError: Error: field larger than field limit (131072) at substancenet_census_inventory.py:880 (_text_table) \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023-features-0001.csv.gz; Error: field larger than field limit (131072) at substancenet_census_inventory.py:880 (_text_table) \| affected evidence: snapshots/first-2025-12/row_05/CoC_GIS_National_Boundary_2023-features-0101.csv.gz; Error: field larger than field limit (131072) at substancenet_census_inven |
| 6 | Census Gazetteer county file | Complete | profiled | done | done | 24 | 12 | Native profile complete; shared analysis pending. |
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
| 32 | CDC PLACES | Complete | profiled | done | done | 30 | 35 | Native profile complete; shared analysis pending. |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | profiled | done | done | 85 | 37 | Native profile complete; shared analysis pending. |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | profiled | done | done | 79 | 24 | Native profile complete; shared analysis pending. |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | profiled | done | done | 1147 | 83 | Native profile complete; shared analysis pending. |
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
| 56 | LEHD origin-destination files | Complete with limitations | running | done | pending | 18440 | 0 | Row 56: extracting retained schemas and field documentation |
| 57 | IRS county-to-county migration | Complete with limitations | profiled | done | done | 35 | 193 | Native profile complete; shared analysis pending. |
| 58 | ACS county-to-county migration flows | Complete with limitations | running | done | pending | 845 | 0 | Row 58: profiled or described 75/845 assets |
| 59 | FHWA National Highway System | Complete | running | done | pending | 6958 | 0 | Inventory complete. |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | inventoried | done | pending | 27 | 0 | Inventory complete. |

## Publication and resources

Current publication state: pending.
Last confirmed remote checkpoint before this report: none at none.
Any local checkpoint newer than that confirmation is pending until a successful push.
Publication issue: Git push failed: fatal: could not read Username for 'https://github.com': terminal prompts disabled .
Profile allowance reserved: 1865658632/4294967296 bytes. Reported profile reads: 1637086019 bytes.
Deterministic census model calls: 0. Run estimate: USD 0.0000. Cumulative project estimate: USD 603.7719.
