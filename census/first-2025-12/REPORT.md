# SubstanceNet census

Snapshot: **first-2025-12**. Census result: **complete_with_limitations**.
Input revision: 82d410e2b52f09ce353388ae14d30bd0ff542989.
Run: 20261213T174700Z-census-936e0976. Report generated: 2026-12-13T19:05:33.125461+00:00.

Available census records cover **55/55 selected sources**, **66,605 asset records**, **120,794 native table/partition records**, and **245,467 source-qualified field records**.
Asset records include provenance and multiple representations. Field slots are not a count of distinct scientific concepts, and table row counts are not summed into a global unique-observation count.

Collection dispositions: Complete: 15; Complete with limitations: 39; Excluded from first version: 1.

[Catalog and evidence manifest](MANIFEST.json) · [Progress](PROGRESS.md) · [Metadata checkpoint](METADATA_CHECKPOINT.md)

All selected source rows are represented. Evidence limitations remain explicit.

Census metadata assessed: **55/55 sources**. Pending metadata sources: **0**. Measurement groups complete: **537/537**. These are evidence/work counts, not an elapsed-time percentage.

Native metadata and storage findings are available; the original four-source comparison is explicitly deferred pending its source identities.

## Storage

| Quantity | Known subtotal and unresolved contribution |
|---|---|
| Distinct acquired originals | 107,050,295,144 bytes (99.698 GiB); 16,176 further registered objects have unresolved original/derived classification |
| Source-assigned retained objects | 193,380,079,131 bytes (180.099 GiB) |
| Existing derived objects | 22,403,037,413 bytes (20.864 GiB) |
| Interpretation/provenance objects | 815,604,292 bytes (0.760 GiB) |
| Retained objects with unresolved role | 11,163,319,617 bytes (10.397 GiB) |
| Cataloged physical locations | 196,316,037,692 bytes + 0 locations without a supported size |

The reference-native package retains every source-assigned acquired object and its catalog, including source-assigned private outputs. Originals and existing derived representations remain separately identifiable. Its archival package shares those same objects; adding both totals would double-count them. Unassigned production material remains separately inventoried. Git objects and decoded working space are not inferred from compressed sizes.

### Candidate representations

| Candidate | Scope | Size |
|---|---|---|
| Reference-native master | Retain every acquired object with explicit identities and interpretation metadata | 195,388,721,832 known bytes + 0 unresolved object sizes |
| Mixed native/Parquet analytical representation | Add encodings for every supported table in measured compatible groups; retain all other native structures and originals | 23,446,225,234–25,435,341,340 additional conditional bytes across 76165 native tables in 15452 acquired objects |

The conversion plan covers 76,355 tables in 537 source/format/type-layout/grain groups. 190 tables lack a supported full count or decoded size for extrapolation and remain native in this mixed scenario. Another 44,320 typed, remote-recorded, or non-tabular structures retain their native representation. Their retained bytes remain in the whole-collection native subtotal. An all-Parquet total is not asserted where those conversions are unsupported.

No complete master was constructed. Compatible-layout representative densities support explicitly conditional size scenarios. Compression ratios are not transferred between sources or incompatible type/layout groups. Estimates across compatible layouts remain explicitly conditional. A material unknown remains explicit rather than receiving an invented finite bound.

## Native types and temporal coverage

| Row | Source | Known retained bytes | Formats / field types | Native grain | Recorded temporality | Census metadata |
|---:|---|---:|---|---|---|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crossw… | 45,243,106 | csv.gz, json, md, txt, xlsx; recorded types: native JSON, string (native spelling retained), workbook cell; 117 logical annotations not separately recorded; 78 logical types unres… | ["Unspecified in retained metadata","county","multiple administrative levels"] | {"coverage_end":["2015","2016","2017","2018","2019","2020","2021","2022","2023","2024","2025","2010","2013"],"coverage_start":["2015","2016","2017","2018","2019","2020","2021","2022","2023","2024","2025","2010","1970","2014"],"native_time_step":["annual vintage","one transition"… | Assessed; 3 findings |
| 2 | Census county population estimates | 6,296,597,429 | csv, csv.gz, json, md, part001, part002, part003, py, tsv.gz, xlsx, zip; recorded types: native JSON, string (native spelling retained), workbook cell; 6421 logical annotations no… | ["Puerto Rico municipio","Puerto Rico municipio and any published summaries","Unspecified in retained metadata","county and higher summaries","county or equiva… | {"coverage_end":["2020-07-01","2015-07-01","2016-07-01","2017-07-01","2018-07-01","2020; final month not verified for code 13","2019-07-01","2020-04-01","2021-07-01","2022-07-01","2023-07-01","2024-07-01","2025-07-01"],"coverage_start":["2010-04-01","2014-07-01","2015-07-01","20… | Assessed; 3 findings |
| 3 | OMB metropolitan and micropolitan delineation files | 16,572,254 | csv.gz, json, pdf, xls, xlsx; recorded types: native JSON, native workbook cell, string (native spelling retained), workbook cell; 53 logical annotations not separately recorded; … | ["Unspecified in retained metadata","county"] | {"coverage_end":["2015-07","2017-08","2018-04","2018-09","2020-03","2023-07"],"coverage_start":["2015-07","2017-08","2018-04","2018-09","2020-03","2023-07"],"native_time_step":["dated delineation"],"release":["2015-07","2017-08","2018-04","2018-09","2020-03","2023-07"]} | Assessed; 3 findings |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | 377,753,425 | csv.gz, json, txt; recorded types: native JSON, string (native spelling retained); 66 logical annotations not separately recorded; 48 logical types unresolved; 48 data types unspe… | ["Unspecified in retained metadata","ZCTA and county relationship","postal ZIP to published geoid"] | {"coverage_end":["2017 Q1","2017 Q2","2017 Q3","2017 Q4","2018 Q1","2018 Q2","2018 Q3","2018 Q4","2019 Q1","2019 Q2","2019 Q3","2019 Q4","2020 Q1","2020 Q2","2020 Q3","2020 Q4","2021 Q1","2021 Q2","2021 Q3","2021 Q4","2022 Q1","2022 Q2","2022 Q3","2022 Q4","2023 Q1","2023 Q2","2… | Assessed; 3 findings |
| 5 | HUD Continuum of Care boundary files | 1,819,878,747 | csv.gz, json, md, zip; recorded types: float, native JSON, str:255, string (native spelling retained); 131 logical annotations not separately recorded; 114 logical types unresolve… | ["Continuum of Care","Unspecified in retained metadata","continuum of care"] | {"coverage_end":["2023","2024","2025","2016","2017","2018","2019","2020","2021","2022"],"coverage_start":["2023","2024","2025","2016","2017","2018","2019","2020","2021","2022"],"native_time_step":["annual boundary edition"],"release":["CoC_GIS_National_Boundary_2023","CoC_GIS_Na… | Assessed; 3 findings |
| 6 | Census Gazetteer county file | 4,308,130 | csv.gz, json, md, zip; recorded types: native JSON, string (native spelling retained); 33 logical annotations not separately recorded | ["Unspecified in retained metadata","county"] | {"coverage_end":["2016","2017","2018","2019","2020","2021","2022","2023","2024","2025"],"coverage_start":["2016","2017","2018","2019","2020","2021","2022","2023","2024","2025"],"native_time_step":["per vintage"],"release":["2016","2017","2018","2019","2020","2021","2022","2023",… | Assessed; 3 findings |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | 651,661 | csv, csv.gz, json, xlsx; recorded types: native JSON, string (native spelling retained), workbook cell; 30 logical annotations not separately recorded | ["Unspecified in retained metadata","county or county equivalent"] | {"coverage_end":["2023","2013"],"coverage_start":["2023","1990-based"],"native_time_step":["classification edition"],"release":["2023","2013"]} | Assessed; 3 findings |
| 8 | HIDTA county designations | 7,644,337 | csv, htm, html, json, pdf; recorded types: string (native spelling retained); 72 logical annotations not separately recorded; 8 logical types unresolved; 8 data types unspecified | ["Unspecified in retained metadata"] | {"coverage_end":["2016-04-21","2017-09-29","2018-05-07","2018-10-16","2019-09-11","2020-06-04","2020-06-11","2021-05-24","2022-07-27","2024-10-28","mixed reference dates within annual report","2025-09-22"],"coverage_start":["2016-04-21","2017-09-29","2018-05-07","2018-10-16","20… | Assessed; 3 findings |
| 9 | CDC WONDER multiple cause of death | 468,629,946 | json, parquet, tsv; recorded types: native JSON, string, string (native spelling retained); 162 logical annotations not separately recorded | ["US county of residence excluding Puerto Rico","Unspecified in retained metadata"] | {"coverage_end":["2018-12","2018-02","2018-04","2018-06","2018-08","2018-10","2018-01","2018-03","2018-05","2018-07","2018-09","2018-11","2019-12","2019-02","2019-04","2019-06","2019-08","2019-10","2019-01","2019-03","2019-05","2019-07","2019-09","2019-11","2020-12","2020-02","2… | Assessed; 3 findings |
| 10 | CDC provisional county overdose counts | 51,603,186 | csv, csv.gz, json, md, py; recorded types: string (native spelling retained); 43 logical annotations not separately recorded; 2 logical types unresolved; 2 data types unspecified | ["Unspecified in retained metadata","county of residence"] | {"coverage_end":["2026-03-31"],"coverage_start":["2019-02-01"],"native_time_step":["rolling 12 months ending monthly"],"release":["Data as of 10/04/2026"]} | Assessed; 3 findings |
| 11 | NCHS model-based county overdose rates | 78,993,540 | csv, csv.gz, json, md, xlsx; recorded types: calendar_date, native JSON, number, string (native spelling retained), text; 149 logical annotations not separately recorded; 24 logic… | ["Unspecified in retained metadata","county or equivalent","county or equivalent of residence"] | {"coverage_end":["not applicable (documentation)","2016-12-31","2015-12-31","2026-07-31","2021-12-31"],"coverage_start":["not applicable (documentation)","1999-01-01","2019-01-01","2003-01-01"],"native_time_step":["not applicable (documentation)","annual","annual and trailing tw… | Assessed; 3 findings |
| 12 | CDC provisional overdose counts by drug class | 24,004,916 | csv, csv.gz, json; recorded types: string (native spelling retained); 61 logical annotations not separately recorded; 38 logical types unresolved; 38 data types unspecified | ["HHS region and national","Unspecified in retained metadata","state reporting jurisdiction and national"] | {"coverage_end":["2025-12-31","2026-06-30"],"coverage_start":["2018-02-01","2014-02-01"],"native_time_step":["12 months ending monthly"],"release":["8hzs-zshh; rows updated 2026-07-15","xkb8-kh2a; rows updated 2026-11-10"]} | Assessed; 3 findings |
| 13 | NCHS provisional COVID-19 deaths by county | 139,122,943 | csv, csv.gz, json; recorded types: string (native spelling retained); 36 logical annotations not separately recorded; 2 logical types unresolved; 2 data types unspecified | ["Unspecified in retained metadata","county of occurrence"] | {"coverage_end":["2020-08-08","2021-03-20","2021-10-30","2022-06-11","2023-01-21","2023-04-01"],"coverage_start":["2019-12-29","2020-08-02","2021-03-14","2021-10-24","2022-06-05","2023-01-15"],"native_time_step":["MMWR week"],"release":["Analysis date 2023-04-05"]} | Assessed; 3 findings |
| 14 | CDC opioid dispensing rates | 13,630,288 | csv, html, json, md, py; recorded types: native JSON, string (native spelling retained); 68 logical annotations not separately recorded; 3 logical types unresolved; 3 data types u… | ["Unspecified in retained metadata","county map; accompanying page also describes states"] | {"coverage_end":["2024","2017","2018","2020"],"coverage_start":["2019","2017","2018","2020"],"native_time_step":["annual"],"release":["CDC County Opioid Dispensing Rates, 2019–2024 (August 11, 2026 page)","CDC Archives 2017 county page","CDC Archives 2018 county page","CDC Archi… | Assessed; 3 findings |
| 15 | CDC buprenorphine and naloxone dispensing rates | 317,789 | csv, json, md; recorded types: native JSON, string (native spelling retained); 69 logical annotations not separately recorded; 4 logical types unresolved; 4 data types unspecified | ["Unspecified in retained metadata","state of prescriber"] | {"coverage_end":["2024"],"coverage_start":["2019"],"native_time_step":["annual"],"release":["State Buprenorphine Dispensing Rates (August 11, 2026 page)","State Naloxone Dispensing Rates (August 11, 2026 page)"]} | Assessed; 2 findings |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | 77,438,804 | csv, csv.gz, json, pdf; recorded types: string (native spelling retained); 36 logical annotations not separately recorded; 11 logical types unresolved; 11 data types unspecified | ["Unspecified in retained metadata","as documented for the CMS geographic rate product"] | {"coverage_end":["documentation; no observation period","2024"],"coverage_start":["documentation; no observation period","2013"],"native_time_step":["annual"],"release":["Medicare Part D Opioid Prescribing Rates - by Geography Methodology","Medicare Part D Opioid Prescribing Rat… | Assessed; 3 findings |
| 17 | CMS Medicaid opioid prescribing rates by geography | 89,010,675 | csv, csv.gz, json, pdf; recorded types: string (native spelling retained); 30 logical annotations not separately recorded; 9 logical types unresolved; 9 data types unspecified | ["Unspecified in retained metadata","as documented for the CMS geographic rate product"] | {"coverage_end":["documentation; no observation period","2024"],"coverage_start":["documentation; no observation period","2013"],"native_time_step":["annual"],"release":["Medicaid Opioid Prescribing Rates - by Geography Methodology","Medicaid Opioid Prescribing Rates - by Geogra… | Assessed; 3 findings |
| 18 | CMS Medicare Part D prescribers | 8,368,633,934 | csv, json, jsonl, jsonl.gz, md, py; recorded types: Unknown, string; logical recorded: string; 168 logical types unresolved; 84 data types unspecified | ["Unspecified in retained metadata","prescriber address"] | {"coverage_end":["2017-12-31","2018-12-31","2019-12-31","2020-12-31","2021-12-31","2022-12-31","2023-12-31","2024-12-31"],"coverage_start":["2017-01-01","2018-01-01","2019-01-01","2020-01-01","2021-01-01","2022-01-01","2023-01-01","2024-01-01"],"flag_to_dependent_fields":[{"Antp…; filename/inferred hints separately recorded | Assessed; 2 findings |
| 21 | DEA NFLIS-Drug public data | 26,893,756 | csv, csv.gz, json, json.gz, md, txt, zip; recorded types: native JSON, string (native spelling retained), workbook cell; 34216 logical annotations not separately recorded; 1506 lo… | ["United States and subnational tables; see individual table titles","Unspecified in retained metadata"] | {"coverage_end":["2007","2008","2009","2010","2011","2012","2013","2014","2015","2016","2017","2018","2019","2020","2021","2022"],"coverage_start":["2007","2008","2009","2010","2011","2012","2013","2014","2015","2016","2017","2018","2019","2020","2021","2022"],"native_time_step"… | Assessed; 3 findings |
| 22 | DEA ARCOS retail drug summary reports | 170,006,713 | body, csv, csv.gz, json, md, pdf; recorded types: native JSON, string (native spelling retained); 130 logical annotations not separately recorded; 6792 logical types unresolved; 6… | ["Unspecified in retained metadata"] | {"coverage_end":["2015-12-31","2016-12-31","2017-12-31","2018-12-31","2019-12-31","2020-12-31","2021-12-31","2022-12-31","2023-12-31","2024-12-31","2025-12-31"],"coverage_start":["2015-01-01","2016-01-01","2017-01-01","2018-01-01","2019-01-01","2020-01-01","2021-01-01","2022-01-… | Assessed; 3 findings |
| 23 | CBP nationwide drug seizures | 7,487,772 | csv, csv.gz, json, pdf; recorded types: string (native spelling retained); 28 logical annotations not separately recorded; 2 logical types unresolved; 2 data types unspecified | ["CBP area of responsibility","CBP field office or sector","Unspecified in retained metadata"] | {"coverage_end":["not applicable; documentation","2022-09","2023-09","2024-09","2025-09","2026-09","2026-10"],"coverage_start":["not applicable; documentation","2018-10","2019-10","2020-10","2022-10","2023-10"],"native_time_step":["month in fiscal year"],"release":["Nationwide D… | Assessed; 3 findings |
| 24 | CDC AtlasPlus | 12,757,730 | csv, csv.gz, json; recorded types: native JSON, string (native spelling retained); 82 logical annotations not separately recorded; 11 logical types unresolved; 11 data types unspe… | ["Unspecified in retained metadata","county or county equivalent","map geography lookup including counties and county equivalents","state or state-level jurisd… | {"coverage_end":["2017-12-31","2018-12-31","2019-12-31","2020-12-31","2021-12-31","2022-12-31","2023-12-31","2026-12-31","not applicable to selector metadata"],"coverage_start":["2017-01-01","2018-01-01","2019-01-01","2020-01-01","2021-01-01","2022-01-01","2023-01-01","2008-01-0… | Assessed; 3 findings |
| 26 | CMS NPPES provider registry | 0 | body, json, md; recorded types: unresolved | Unresolved | Unresolved | Assessed; 0 findings |
| 27 | HRSA shortage area designations | 23,085,344 | csv, htm, html, json, md, pdf, txt, xlsx; recorded types: native JSON, string (native spelling retained), workbook cell; 75 logical annotations not separately recorded; 29 logical… | ["Native county/equivalent labels and facility, population group or geographic area designations","Unspecified in retained metadata","facility, geographic area… | {"coverage_end":["2016-07-01","2017-06-26","2018-07-02","2019-06-25","2020-06-15","2021-07-07","2022-07-07","2023-07-03","2024-01-02","2024-07-01","2024-11-05","2024-10-15"],"coverage_start":["2016-07-01","2017-06-26","2018-07-02","2019-06-25","2020-06-15","2021-07-07","2022-07-… | Assessed; 3 findings |
| 28 | HRSA health center sites | 50,376,025 | csv, csv.gz, json, md, original, xlsx; recorded types: string (native spelling retained), workbook cell; 446 logical annotations not separately recorded | ["Unspecified in retained metadata","site address"] | {"coverage_end":["2022-01-21","2023-03-22","2024-05-31","2025-11-16","2021-03-17"],"coverage_start":["2022-01-21","2023-03-22","2024-05-31","2025-11-16","2021-03-17"],"native_time_step":["as of warehouse refresh"],"release":["Warehouse refresh 2022-01-21","Warehouse refresh 2023… | Assessed; 3 findings |
| 29 | CMS Provider of Services file | 10,798,853,720 | csv, csv.gz, json, md, py, zip; recorded types: native JSON, string (native spelling retained); 1212 logical annotations not separately recorded; 1226 logical types unresolved; 12… | ["Native provider addresses and county identifiers; no inferred location or boundary vintage","Unspecified in retained metadata","native provider/address ident… | {"coverage_end":["2025-06-30","2025-09-30","2025-12-31","2022-06-30","2022-09-30","2019-03-31","2020-03-31","2021-03-31","2022-03-31","2023-03-31","2024-03-31","2025-03-31","2019-06-30","2020-06-30","2021-06-30","2023-06-30","2024-06-30","2019-09-30","2020-09-30","2021-09-30","2… | Assessed; 3 findings |
| 32 | CDC PLACES | 514,039,684 | csv, csv.gz, json; recorded types: string (native spelling retained); 120 logical annotations not separately recorded; 1238 logical types unresolved; 1238 data types unspecified | ["Unspecified in retained metadata","county and national summary records"] | {"coverage_end":["2020","2018","2022","2021","2019","2023"],"coverage_start":["2019","2017","2021","2020","2018","2022"],"native_time_step":["survey year"],"release":["PLACES: Local Data for Better Health, County Data 2022 release","PLACES: Local Data for Better Health, County D… | Assessed; 3 findings |
| 33 | Census Small Area Health Insurance Estimates | 853,159,339 | json, tsv.gz, zip; recorded types: string (native spelling retained); 49 logical annotations not separately recorded; 14 logical types unresolved; 14 data types unspecified | ["Unspecified in retained metadata","state and county"] | {"coverage_end":["2014","2015","2016","2017","2018","2019","2020","2021","2022","2023","2024"],"coverage_start":["2014","2015","2016","2017","2018","2019","2020","2021","2022","2023","2024"],"native_time_step":["annual"],"release":["2014 SAHIE","2015 SAHIE","2016 SAHIE","2017 SA… | Assessed; 3 findings |
| 34 | BLS Local Area Unemployment Statistics | 448,622,478 | csv.gz, json, patch, tar, tsv, txt, unknown; recorded types: native JSON, string (native spelling retained); 100 logical annotations not separately recorded; 4 logical types unres… | ["BLS lookup table","Unspecified in retained metadata","county and equivalent"] | {"coverage_end":["not applicable to lookup","2026-10-31"],"coverage_start":["not applicable to lookup","1990-01-01"],"native_time_step":["lookup table","month and annual average"],"release":["la.area.txt","la.area_type.txt","la.data.64.County.txt","la.footnote.txt","la.measure.t… | Assessed; 3 findings |
| 35 | BLS Quarterly Census of Employment and Wages | 11,222,204,303 | csv, csv.gz, json, parquet, patch, tar, unknown, zip; recorded types: Numeric, Text, string, string (native spelling retained); 169 logical annotations not separately recorded | ["BLS area; includes counties and statewide records","BLS areas. Includes counties, state areas and other published aggregates.","Unspecified in retained metad… | {"coverage_end":["2017-12-31","2018-12-31","2019-12-31","2020-12-31","2021-12-31","2022-12-31","2023-12-31","2024-12-31","2025-12-31","not applicable"],"coverage_start":["2017-01-01","2018-01-01","2019-01-01","2020-01-01","2021-01-01","2022-01-01","2023-01-01","2024-01-01","2025… | Assessed; 2 findings |
| 36 | BEA county personal income | 171,419,420 | csv.gz, html, json, md, txt, zip; recorded types: native JSON, native XML element or attribute, string (native spelling retained); 173 logical annotations not separately recorded;… | ["BEA county, county equivalent, or combination area","Unspecified in retained metadata","county, combination area, state, region, nation and statistical areas… | {"coverage_end":["2022","2025","Not applicable"],"coverage_start":["1969","2017","Not applicable"],"native_time_step":["annual","Not applicable"],"release":["November 16, 2023","December 2, 2026","Documentation retrieved with the December 2026 iTable queries"]} | Assessed; 3 findings |
| 37 | Census Small Area Income and Poverty Estimates | 37,231,757 | csv.gz, html, json, txt, xls; recorded types: native JSON, native workbook cell, string (native spelling retained); 160 logical annotations not separately recorded; 54 logical typ… | ["United States, state and county","Unspecified in retained metadata","nation, state and county"] | {"coverage_end":["2015","2016","2017","2018","2019","2020","2021","2022","2023","2024","2025-12-31"],"coverage_start":["2015","2016","2017","2018","2019","2020","2021","2022","2023","2024","2025-01-01"],"native_time_step":["annual"],"release":["2015","2016","2017","2018","2019",… | Assessed; 3 findings |
| 38 | Census County Business Patterns | 1,369,216,007 | csv.gz, json, tsv.gz, zip; recorded types: string (native spelling retained); 182 logical annotations not separately recorded; 160 logical types unresolved; 160 data types unspeci… | ["Unspecified in retained metadata","county and county equivalent; includes county unspecified categories"] | {"coverage_end":["2014","2015","2016","2017","2018","2019","2020","2021","2022","2023"],"coverage_start":["2014","2015","2016","2017","2018","2019","2020","2021","2022","2023"],"native_time_step":["annual"],"release":["County Business Patterns: 2014","County Business Patterns: 2… | Assessed; 3 findings |
| 39 | Census SNAP recipient estimates | 4,286,168 | csv, csv.gz, json, py, xls; recorded types: native workbook cell, string (native spelling retained); 82 logical annotations not separately recorded; 1 logical types unresolved; 1 … | ["Unspecified in retained metadata","state and county"] | {"coverage_end":["2023-07"],"coverage_start":["1989-07"],"native_time_step":["annual July reference"],"release":["Source: U.S. Census Bureau, Small Area Income and Poverty Estimates (SAIPE) Program, January 2026, Project No. P-7502872 / Approval CBDRB-FY25-0429.","Table:  County… | Assessed; 3 findings |
| 40 | HUD Fair Market Rents | 34,866,326 | csv, csv.gz, htm, json, pdf, xls, xlsx; recorded types: native workbook cell, string (native spelling retained), workbook cell; 228 logical annotations not separately recorded; 18… | ["HUD FMR areas and native county, county subdivision or territorial listings","HUD FMR areas; source rows represent HUD county, county subdivision or territor… | {"coverage_end":["FY 2017","FY 2018","FY 2019","FY 2020","FY 2021","FY 2022","FY 2023","FY 2024","FY 2025","2018-09-30","2019-09-30","2017-09-30","2020-09-30","2021-09-30","2022-09-30","2023-09-30","2024-09-30","2025-09-30","2026-09-30"],"coverage_start":["FY 2017; see effective… | Assessed; 3 findings |
| 41 | FHFA House Price Index | 11,035,789 | csv.gz, json, xlsx; recorded types: native JSON, string (native spelling retained), workbook cell; 26 logical annotations not separately recorded; 8 logical types unresolved; 8 da… | ["Unspecified in retained metadata","county"] | {"coverage_end":["2025"],"coverage_start":["1975"],"native_time_step":["annual"],"release":["March 31, 2026"]} | Assessed; 3 findings |
| 42 | Census Building Permits Survey | 9,780,140 | csv.gz, json, txt, xlsx; recorded types: string (native spelling retained); 82 logical annotations not separately recorded; 41 logical types unresolved; 41 data types unspecified | ["Island Areas; see native area fields","Puerto Rico core based statistical area","Unspecified in retained metadata","county"] | {"coverage_end":["2022","2023","2024","2025","2015","2016","2017","2018","2019","2020","2021"],"coverage_start":["2022","2023","2024","2025","2015","2016","2017","2018","2019","2020","2021"],"native_time_step":["annual"],"release":["2022","2023","2024","2025","2015","2016","2017… | Assessed; 3 findings |
| 43 | HUD Comprehensive Housing Affordability Strategy | 908,262,132 | csv.gz, json, parquet, zip; recorded types: native JSON, string, string (native spelling retained), workbook cell; 14498 logical annotations not separately recorded; 20704 logical… | ["Unspecified in retained metadata","county","county and county equivalent, Census summary level 050","publisher county identifiers"] | {"coverage_end":["2017-12-31","2018-12-31","2019-12-31","2020-12-31","2021-12-31","2022-12-31","2023-12-31","not stated"],"coverage_start":["2013-01-01","2014-01-01","2015-01-01","2016-01-01","2017-01-01","2018-01-01","2019-01-01","not stated"],"edition":["2015thru2019","2017thr… | Assessed; 3 findings |
| 44 | HUD Point-in-Time counts | 673,261,615 | csv, json, pdf; recorded types: native JSON, string (native spelling retained); 38 logical annotations not separately recorded; 1982 logical types unresolved; 1982 data types unsp… | ["Unspecified in retained metadata"] | {"coverage_end":["2017-01-24","2018-01-23","2019-01-22","2020-01-28","2021-01-26","2022-01-25","2023-01-30","2024-01-29","2025-01-27","2021-01-25","2022-02-22","2023-01-24","2024-01-23","2025-01-28","2020-01-27","2021-01-24","2022-01-24","2023-01-23","2024-01-22","2017-01-26","2… | Assessed; 3 findings |
| 45 | Eviction Lab | 18,597,238 | csv, csv.gz, json, md, txt, xlsx; recorded types: string (native spelling retained); 152 logical annotations not separately recorded; 64 logical types unresolved; 64 data types un… | ["Unspecified in retained metadata","county"] | {"coverage_end":["not applicable; documentation","2023-04-01","2023-04-02","2018","2026-10"],"coverage_start":["not applicable; documentation","2020-01-01","2019-12-29","2000","2020-01"],"native_time_step":["not applicable; documentation","month","week","year"],"release":["Estim… | Assessed; 3 findings |
| 46 | FBI Crime Data Explorer | 8,478,467,803 | body, csv, csv.gz, json, md, parquet, patch, zip; recorded types: bigint, bool, character varying(1), character varying(10), character varying(100), character varying(1000), chara… | ["Native reporting agency. County attribution is a separate construction decision.","Unspecified in retained metadata","reporting agency"] | {"coverage_end":["2021","2022","2023","2024","2025","2017","2018","2019","2020","Not applicable: layout documentation"],"coverage_start":["2021","2022","2023","2024","2025","2017","2018","2019","2020","Not applicable: layout documentation"],"native_time_step":["incident and repo… | Assessed; 3 findings |
| 47 | ACS 5-year county tables | 84,662,059,763 | csv.gz, json, json.gz, parquet, part0001, part0002, part0003, part0004, part0005, part0006, part0007, part001, part002, part003, part004, part005, part006, part007, py, tar, tar.g… | ["Multiple ACS geographies; native 2016 geography lookup, including Puerto Rico.","Multiple published ACS geographies, including counties and Puerto Rico","Uns… | {"coverage_end":["2016-12-31","2023-12-31","2024-12-31","2017-12-31","2018-12-31","2019-12-31","2020-12-31","2021-12-31","2022-12-31"],"coverage_start":["2012-01-01","2019-01-01","2020-01-01","2013-01-01","2014-01-01","2015-01-01","2016-01-01","2017-01-01","2018-01-01"],"geo_vin…; filename/inferred hints separately recorded | Assessed; 4 findings |
| 48 | CDC Social Vulnerability Index | 45,805,122 | csv, csv.gz, json; recorded types: string (native spelling retained); 318 logical annotations not separately recorded; 562 logical types unresolved; 562 data types unspecified | ["Unspecified in retained metadata","county; Alabama ranking cohort","county; Alaska ranking cohort","county; Arizona ranking cohort","county; Arkansas ranking… | {"coverage_end":["2016 (ACS input window)","2018 (ACS input window)","2020 (ACS input window)","2022 (ACS input window)"],"coverage_start":["2012 (ACS input window)","2014 (ACS input window)","2016 (ACS input window)","2018 (ACS input window)"],"native_time_step":["index edition… | Assessed; 3 findings |
| 49 | USDA rural-urban continuum codes | 821,093 | csv.gz, json, xls, xlsx; recorded types: native JSON, native workbook cell, string (native spelling retained), workbook cell; 38 logical annotations not separately recorded; 12 lo… | ["Unspecified in retained metadata","county or county equivalent"] | {"coverage_end":["2013","2023"],"coverage_start":["2010","2020"],"native_time_step":["decennial classification edition"],"release":["2013","2023"]} | Assessed; 3 findings |
| 50 | FCC broadband data | 17,191,362,669 | csv.gz, json, tar; recorded types: number, text; 49 logical annotations not separately recorded; 8334 logical types unresolved; 8334 data types unspecified | ["Provider/technology claims at 2010 Census blocks","Unspecified in retained metadata"] | {"coverage_end":["2017-12-31","2021-06-30","2019-06-30","2020-06-30","2018-06-30","2017-06-30","2020-12-31","2019-12-31","2018-12-31"],"coverage_start":["2017-12-31","2021-06-30","2019-06-30","2020-06-30","2018-06-30","2017-06-30","2020-12-31","2019-12-31","2018-12-31"],"native_… | Assessed; 2 findings |
| 51 | MIT Election Lab county presidential returns | 10,500,306 | csv, csv.gz, json, md, tab; recorded types: string (native spelling retained); 38 logical annotations not separately recorded; 2 logical types unresolved; 2 data types unspecified | ["Unspecified in retained metadata","county and other election reporting areas","documentation"] | {"coverage_end":["not stated","2024"],"coverage_start":["not stated","2000"],"native_time_step":["documentation","presidential election year"],"release":["V17"]} | Assessed; 3 findings |
| 52 | Joint Economic Committee social capital index | 5,952,827 | csv.gz, json, xlsx; recorded types: string (native spelling retained), workbook cell; 376 logical annotations not separately recorded; 264 logical types unresolved; 264 data types… | ["Unspecified in retained metadata","county and state"] | {"coverage_end":["mixed input periods; no common end"],"coverage_start":["mixed input periods; no common start"],"native_time_step":["cross-section"],"release":["April 11, 2018"]} | Assessed; 3 findings |
| 53 | Opportunity Insights Social Capital Atlas | 1,811,318 | csv, csv.gz, json, pdf, txt; recorded types: string (native spelling retained); 37 logical annotations not separately recorded; 26 logical types unresolved; 26 data types unspecif… | ["Unspecified in retained metadata","county"] | {"coverage_end":["not stated"],"coverage_start":["not stated"],"native_time_step":["static"],"release":["August 1, 2022 Social Capital Atlas"]} | Assessed; 3 findings |
| 54 | Census county adjacency file | 6,023,837 | csv.gz, json, txt; recorded types: native JSON, string (native spelling retained); 27 logical annotations not separately recorded | ["Unspecified in retained metadata","county pair"] | {"coverage_end":["2010","2023","2024","2025"],"coverage_start":["2010","2023","2024","2025"],"native_time_step":["per vintage"],"release":["2010","2023","2024","2025"]} | Assessed; 3 findings |
| 55 | ACS county-to-county commuting flows | 105,459,321 | csv.gz, json, xlsx; recorded types: native JSON, string (native spelling retained); 93 logical annotations not separately recorded; 12 logical types unresolved; 12 data types unsp… | ["Unspecified in retained metadata"] | {"coverage_end":["2010-12-31","2013-12-31","2015-12-31","2020-12-31"],"coverage_start":["2006-01-01","2009-01-01","2011-01-01","2016-01-01"],"native_time_step":["pooled five-year estimates"],"release":["Table 1. Residence County to Workplace County Flows for the United States an… | Assessed; 3 findings |
| 56 | LEHD origin-destination files | 34,457,221,447 | csv.gz, html, json, parquet; recorded types: Char, Char15, Num, int16, int64, native JSON, string; 82 logical annotations not separately recorded; 13 logical types unresolved; 13 … | ["Unspecified in retained metadata","directed census tabulation block pair"] | {"coverage_end":["2017-12-31","2018-12-31","2019-12-31","2020-12-31","2021-12-31","2022-12-31","2023-12-31","2024-12-31"],"coverage_start":["2017-01-01","2018-01-01","2019-01-01","2020-01-01","2021-01-01","2022-01-01","2023-01-01","2024-01-01"],"native_time_step":["annual"],"rel… | Assessed; 2 findings |
| 57 | IRS county-to-county migration | 153,760,177 | csv.gz, json, zip; recorded types: native JSON, native workbook cell, string (native spelling retained), workbook cell; 4590 logical annotations not separately recorded | ["Unspecified in retained metadata","county and state flows, including summaries"] | {"coverage_end":["2017","2018","2019","2020","2021","2022","2023","2024"],"coverage_start":["2016","2017","2018","2019","2020","2021","2022","2023"],"native_time_step":["consecutive filing-year pair"],"release":["2016–2017 migration data","2017–2018 migration data","2018–2019 mi… | Assessed; 3 findings |
| 58 | ACS county-to-county migration flows | 1,906,124,731 | csv.gz, json, md, xlsx; recorded types: native JSON, string (native spelling retained), workbook cell; 273 logical annotations not separately recorded; 362 logical types unresolve… | ["Unspecified in retained metadata","previous and current residences; counties, equivalents and noncounty origins"] | {"coverage_end":["2014-12-31","2015-12-31","2016-12-31","2017-12-31","2018-12-31","2019-12-31","2020-12-31"],"coverage_start":["2010-01-01","2011-01-01","2012-01-01","2013-01-01","2014-01-01","2015-01-01","2016-01-01"],"native_time_step":["five-year pooled survey estimate"],"rel… | Assessed; 3 findings |
| 59 | FHWA National Highway System | 615,264,094 | json, zip; recorded types: Unknown, esriFieldTypeDate, esriFieldTypeDouble, esriFieldTypeOID, esriFieldTypeString, object, string (native spelling retained); logical recorded: esr… | ["Unspecified in retained metadata","road segment"] | {"coverage_end":["2024-05-01","2025-08-08"],"coverage_start":["2024-05-01","2025-08-08"],"native_time_step":["dated network edition"],"release":["2024.05.01","2025.08.08"],"temporal_coverage":[[{"evidence":["snapshots/first-2025-12/row_59/2024.05.01-0000000.zip.sidecar.json"],"e…; filename/inferred hints separately recorded | Assessed; 3 findings |
| 61 | NOAA county climate series (nClimDiv) | 493,966,057 | 0-20261105, 0-20261207, json, tsv.gz, txt; recorded types: string (native spelling retained); 45 logical annotations not separately recorded; 7 logical types unresolved; 7 data ty… | ["Unspecified in retained metadata","county or equivalent; NOAA identifier"] | {"coverage_end":["2026","2026-12","not applicable; file documentation"],"coverage_start":["1895","1895-01","not applicable; file documentation"],"native_time_step":["monthly","not applicable"],"release":["v1.0.0-20261105","v1.0.0-20261207","undated documentation in current direc… | Assessed; 3 findings |

[Full source summary](OVERVIEW.json) · [Source comparison CSV](SOURCE_SUMMARY.csv). Inferred filename hints remain separate from recorded temporal facts.

## Contributions by source

Standalone sizes include shared objects. Removal bytes count only objects that no other selected source references. Adding or removing a source from a scientific dataset can have further coverage and alignment consequences that require an explicit construction.

| Row | Source | Native evidence | Assets | Tables | Schema fields | Known retained bytes | Bytes removed with source | Unknown sizes |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crossw… | complete | 66 | 36 | 116 | 45,243,106 | 45,243,106 | 0 |
| 2 | Census county population estimates | complete | 1,352 | 984 | 2,039 | 6,296,597,429 | 6,296,597,429 | 0 |
| 3 | OMB metropolitan and micropolitan delineation files | complete | 34 | 19 | 65 | 16,572,254 | 16,572,254 | 0 |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | complete | 118 | 76 | 104 | 377,753,425 | 377,753,425 | 0 |
| 5 | HUD Continuum of Care boundary files | complete | 424 | 558 | 180 | 1,819,878,747 | 1,819,878,747 | 0 |
| 6 | Census Gazetteer county file | complete | 24 | 12 | 24 | 4,308,130 | 4,308,130 | 0 |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | complete | 9 | 5 | 30 | 651,661 | 651,661 | 0 |
| 8 | HIDTA county designations | complete | 43 | 5 | 31 | 7,644,337 | 7,644,337 | 0 |
| 9 | CDC WONDER multiple cause of death | complete | 2,275 | 1,749 | 47 | 468,629,946 | 468,629,946 | 0 |
| 10 | CDC provisional county overdose counts | complete | 9 | 2 | 30 | 51,603,186 | 51,603,186 | 0 |
| 11 | NCHS model-based county overdose rates | complete | 46 | 15 | 90 | 78,993,540 | 78,993,540 | 0 |
| 12 | CDC provisional overdose counts by drug class | complete | 10 | 4 | 70 | 24,004,916 | 24,004,916 | 0 |
| 13 | NCHS provisional COVID-19 deaths by county | complete | 15 | 7 | 27 | 139,122,943 | 139,122,943 | 0 |
| 14 | CDC opioid dispensing rates | complete | 21 | 6 | 61 | 13,630,288 | 13,630,288 | 0 |
| 15 | CDC buprenorphine and naloxone dispensing rates | complete | 9 | 8 | 60 | 317,789 | 317,789 | 0 |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | complete | 21 | 13 | 40 | 77,438,804 | 77,438,804 | 0 |
| 17 | CMS Medicaid opioid prescribing rates by geography | complete | 21 | 13 | 34 | 89,010,675 | 89,010,675 | 0 |
| 18 | CMS Medicare Part D prescribers | complete | 150 | 122 | 252 | 8,368,633,934 | 8,368,633,934 | 0 |
| 21 | DEA NFLIS-Drug public data | complete | 50 | 108 | 17,799 | 26,893,756 | 26,893,756 | 0 |
| 22 | DEA ARCOS retail drug summary reports | complete | 237 | 69 | 2,369 | 170,006,713 | 170,006,713 | 0 |
| 23 | CBP nationwide drug seizures | complete | 19 | 8 | 23 | 7,487,772 | 7,487,772 | 0 |
| 24 | CDC AtlasPlus | complete | 25 | 14 | 81 | 12,757,730 | 12,757,730 | 0 |
| 26 | CMS NPPES provider registry | complete | 266 | 0 | 0 | 0 | 0 | 0 |
| 27 | HRSA shortage area designations | complete | 101 | 26 | 97 | 23,085,344 | 23,085,344 | 0 |
| 28 | HRSA health center sites | complete | 34 | 18 | 253 | 50,376,025 | 50,376,025 | 0 |
| 29 | CMS Provider of Services file | complete | 991 | 953 | 1,416 | 10,798,853,720 | 10,798,853,720 | 0 |
| 32 | CDC PLACES | complete | 30 | 12 | 313 | 514,039,684 | 514,039,684 | 0 |
| 33 | Census Small Area Health Insurance Estimates | complete | 85 | 48 | 63 | 853,159,339 | 853,159,339 | 0 |
| 34 | BLS Local Area Unemployment Statistics | complete | 79 | 67 | 81 | 448,622,478 | 448,622,478 | 0 |
| 35 | BLS Quarterly Census of Employment and Wages | complete | 1,147 | 40,499 | 168 | 11,222,204,303 | 11,222,204,303 | 0 |
| 36 | BEA county personal income | complete | 220 | 200 | 226 | 171,419,420 | 171,419,420 | 0 |
| 37 | Census Small Area Income and Poverty Estimates | complete | 63 | 32 | 163 | 37,231,757 | 37,231,757 | 0 |
| 38 | Census County Business Patterns | complete | 148 | 125 | 117 | 1,369,216,007 | 1,369,216,007 | 0 |
| 39 | Census SNAP recipient estimates | complete | 10 | 3 | 83 | 4,286,168 | 4,286,168 | 0 |
| 40 | HUD Fair Market Rents | complete | 361 | 47 | 183 | 34,866,326 | 34,866,326 | 0 |
| 41 | FHFA House Price Index | complete | 6 | 3 | 34 | 11,035,789 | 11,035,789 | 0 |
| 42 | Census Building Permits Survey | complete | 40 | 19 | 111 | 9,780,140 | 9,780,140 | 0 |
| 43 | HUD Comprehensive Housing Affordability Strategy | complete | 511 | 1,165 | 21,714 | 908,262,132 | 908,262,132 | 0 |
| 44 | HUD Point-in-Time counts | complete | 7,007 | 12 | 549 | 673,261,615 | 673,261,615 | 0 |
| 45 | Eviction Lab | complete | 40 | 22 | 87 | 18,597,238 | 18,597,238 | 0 |
| 46 | FBI Crime Data Explorer | complete | 1,955 | 36,823 | 957 | 8,478,467,803 | 8,478,467,803 | 0 |
| 47 | ACS 5-year county tables | complete | 21,675 | 15,980 | 187,467 | 84,662,059,763 | 84,662,059,763 | 0 |
| 48 | CDC Social Vulnerability Index | complete | 437 | 216 | 636 | 45,805,122 | 45,805,122 | 0 |
| 49 | USDA rural-urban continuum codes | complete | 11 | 10 | 49 | 821,093 | 821,093 | 0 |
| 50 | FCC broadband data | complete | 36 | 3,356 | 1,722 | 17,191,362,669 | 17,191,362,669 | 0 |
| 51 | MIT Election Lab county presidential returns | complete | 9 | 3 | 30 | 10,500,306 | 10,500,306 | 0 |
| 52 | Joint Economic Committee social capital index | complete | 6 | 10 | 515 | 5,952,827 | 5,952,827 | 0 |
| 53 | Opportunity Insights Social Capital Atlas | complete | 10 | 2 | 62 | 1,811,318 | 1,811,318 | 0 |
| 54 | Census county adjacency file | complete | 15 | 9 | 23 | 6,023,837 | 6,023,837 | 0 |
| 55 | ACS county-to-county commuting flows | complete | 29 | 17 | 41 | 105,459,321 | 105,459,321 | 0 |
| 56 | LEHD origin-destination files | complete | 18,440 | 10,164 | 88 | 34,457,221,447 | 34,457,221,447 | 0 |
| 57 | IRS county-to-county migration | complete | 35 | 1,696 | 797 | 153,760,177 | 153,760,177 | 0 |
| 58 | ACS county-to-county migration flows | complete | 845 | 1,830 | 308 | 1,906,124,731 | 1,906,124,731 | 0 |
| 59 | FHWA National Highway System | complete | 6,958 | 3,582 | 3,494 | 615,264,094 | 615,264,094 | 0 |
| 61 | NOAA county climate series (nClimDiv) | complete | 27 | 12 | 48 | 493,966,057 | 493,966,057 | 0 |

### Four-source reference

The original four-source construction was not identified from an explicit available specification. That decision remains open. Collection and source-removal views cover the available source records identified above; baseline-addition results remain unresolved rather than guessed.

## Relationships and coverage

| Identifier family | Sources | State |
|---|---|---|
| agency_ori | 46 | Conditional; cardinality and joint coverage unmeasured |
| census_zcta | 4, 47 | Conditional; cardinality and joint coverage unmeasured |
| county_code_candidate | 1, 9, 10, 11, 13, 24, 33, 37, 45, 48, 49, 51, 54, 56, 57 | Conditional; cardinality and joint coverage unmeasured |
| county_name_candidate | 1, 2, 4, 8, 9, 10, 11, 13, 14, 33, 42, 45, 46, 47, 48, 49, 51, 53, 54, 59 | Conditional; cardinality and joint coverage unmeasured |
| geographic_identifier_unresolved | 2, 4, 6, 11, 43, 45, 47 | Conditional; cardinality and joint coverage unmeasured |
| postal_zip | 18, 28 | Conditional; cardinality and joint coverage unmeasured |
| provider_npi | 18 | Conditional; cardinality and joint coverage unmeasured |
| state_code_candidate | 1, 10, 15, 33, 37, 42, 46, 57, 61 | Conditional; cardinality and joint coverage unmeasured |

Every source has an assessment in the relationship catalog. A shared field name does not establish a shared meaning. County/ZIP/ZCTA namespaces, geography vintage, pooled periods, populations and denominators remain explicit conditions. Native observation coverage and evidence are attached to each table.

Complete recorded key summaries, where retained, are compared as sets within identical explicit namespace/vintage/time/population/grain scopes. The coverage-comparison catalog gives union, intersection, source-only keys, and baseline additions. These are key counts and do not assert a joined cohort, row multiplicity, or crosswalk allocation.

## Representation measurements

Groups completed: 537/537; pending: 0; cached groups reused: 454. Attempted 232 new probes; completed 69; refinement passes: 68. Charged input allowance: 187,358,954 bytes. Elapsed probe time: 3537.9 seconds.

[Measurement plan and limits](MEASUREMENT_PLAN.json) · [Actual allowances and pending work](MEASUREMENT_ALLOWANCE.json). Reaching an allowance leaves the remaining groups pending and prevents census completion.

| Row | Asset | Sample records | Encoded sample bytes | Full-table scenario |
|---:|---|---:|---:|---|
| 35 | 2022_qtrly_by_area.zip | 996 | 39,560 | 39,560–39,560 bytes; Measured |
| 35 | 2018_qtrly_by_area.zip | 1,004 | 33,322 | 33,322–33,322 bytes; Measured |
| 46 | GA-2018.zip | 816 | 15,218 | 15,218–15,218 bytes; Measured |
| 46 | GA-2018.zip | 922 | 8,923 | 8,923–8,923 bytes; Measured |
| 35 | 2023_qtrly_by_area (1).zip | 976 | 41,155 | 41,155–41,155 bytes; Measured |
| 35 | 2023_qtrly_by_area (1).zip | 1,016 | 36,045 | 36,045–36,045 bytes; Measured |
| 46 | DC-2019.zip | 896 | 10,421 | 10,421–10,421 bytes; Measured |
| 46 | GA-2018.zip | 873 | 16,129 | 16,129–16,129 bytes; Measured |
| 59 | native-2024.05.01-0100000.zip | 1,000 | 10,199 | 11,616,961–11,616,961 bytes; Estimated |
| 46 | UT-2018.zip | 890 | 16,227 | 16,227–16,227 bytes; Measured |
| 46 | GA-2018.zip | 930 | 14,699 | 14,699–14,699 bytes; Measured |
| 46 | GA-2018.zip | 879 | 11,647 | 11,647–11,647 bytes; Measured |
| 46 | AL-2017.zip | 967 | 18,847 | 18,847–18,847 bytes; Measured |
| 46 | WY-2020.zip | 962 | 10,426 | 10,426–10,426 bytes; Measured |
| 33 | sahie-2024-txt.zip | 1,000 | 43,399 | Native retention; full count/decoded bytes unavailable |
| 33 | sahie-2023-sup-csv.zip | 1,000 | 43,126 | Native retention; full count/decoded bytes unavailable |
| 46 | AL-2017.zip | 845 | 12,760 | 12,760–12,760 bytes; Measured |
| 38 | cbp15co.zip | 1,000 | 18,665 | 39,916,635–39,916,635 bytes; Estimated |
| 38 | cbp23co.zip | 1,000 | 22,428 | 24,674,155–24,674,155 bytes; Estimated |
| 34 | la.data.64.County.txt | 1,000 | 4,960 | 26,055,343–30,487,702 bytes; Estimated |
| 34 | la.data.64.County.txt | 4,000 | 16,939 | 26,055,343–30,487,702 bytes; Estimated |
| 9 | D176-2025-suicide-monthly-07.tsv | 1,000 | 11,253 | 70,617–70,617 bytes; Estimated |
| 2 | cc-est2023-syasex-28.csv | 1,000 | 8,606 | 305,317–381,408 bytes; Estimated |
| 2 | cc-est2024-alldata.csv | 1,000 | 138,140 | 48,836,318–48,836,318 bytes; Estimated |
| 44 | regional-counts-2024.csv | 1,000 | 13,388 | 1,180,497–1,180,497 bytes; Estimated |
| 38 | cbp18co.zip | 1,000 | 22,746 | 24,675,448–24,675,448 bytes; Estimated |
| 32 | h3ej-a9ec-2023.csv | 1,000 | 43,934 | 10,389,164–10,389,164 bytes; Estimated |
| 32 | fu4u-a9bh-2024.csv | 1,000 | 44,555 | 11,395,815–11,395,815 bytes; Estimated |
| 13 | ite7-j2w7-offset-400000.csv | 1,000 | 16,044 | 1,624,085–1,624,085 bytes; Estimated |
| 9 | D176-2025-drug-and-alcohol-monthly-03.tsv | 1,000 | 12,053 | 75,646–75,646 bytes; Estimated |
| 57 | 2122migrationdata.zip | 65 | 6,635 | Native retention; full count/decoded bytes unavailable |
| 57 | 2223migrationdata.zip | 1,000 | 22,447 | Native retention; full count/decoded bytes unavailable |
| 2 | CC-EST2020-AGESEX-48.csv | 1,000 | 307,180 | 1,099,569–1,153,200 bytes; Estimated |
| 57 | 1617migrationdata.zip | 1,000 | 16,757 | 1,599,663–1,599,663 bytes; Estimated |
| 36 | CAINC35.zip | 920 | 228,342 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 306,837 | 987,855–987,855 bytes; Estimated |
| 10 | gb4e-yj24.csv | 1,000 | 9,335 | 1,978,595–1,978,595 bytes; Estimated |
| 17 | OMT_MDCD_RY26_P02_V10_YTD24_GEO.csv | 1,000 | 32,146 | 16,371,123–16,371,123 bytes; Estimated |
| 46 | TX-2019.zip | 621 | 59,439 | 59,439–59,439 bytes; Measured |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 309,774 | 1,026,317–1,263,363 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 338,762 | 1,088,000–1,088,000 bytes; Estimated |
| 16 | OMT_MDCR_RY26_P04_V10_Y24_GEO.csv | 1,000 | 46,125 | 15,188,866–15,188,866 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 441,422 | 1,420,893–1,420,893 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 306,837 | 987,855–987,855 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 212 | 5,321 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 736,395 | 2,366,409–2,366,409 bytes; Estimated |
| 9 | D77-2017-suicide-monthly-07.tsv | 1,000 | 10,144 | 63,530–63,530 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 343,366 | 1,139,252–1,446,580 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 486,350 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2015thru2019/2015thru2019-050-csv.zip | 3,220 | 1,122,860 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 481,695 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 3,220 | 1,117,639 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 633,230 | 2,041,007–2,041,007 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 212 | 5,730 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 212 | 5,620 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 446,751 | 1,480,276–1,839,409 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 585,715 | 1,884,069–1,884,069 bytes; Estimated |
| 9 | D176-2025-suicide-annual-01.tsv | 1,000 | 24,122 | 77,045–77,045 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 338,762 | 1,088,000–1,088,000 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 645,012 | 2,059,570–2,059,570 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 745,364 | 2,468,433–3,133,960 bytes; Estimated |
| 12 | xkb8-kh2a.csv | 1,000 | 7,768 | 734,375–734,375 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 441,826 | 1,421,039–1,421,039 bytes; Estimated |
| 2 | cc-est2020int-agesex-all.csv | 1,000 | 325,308 | 12,247,972–12,247,972 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 441,422 | 1,420,893–1,420,893 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 641,007 | 2,120,404–2,635,902 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 631,579 | 2,033,340–2,033,340 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 590,855 | 1,958,189–2,453,697 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 64 | 4,823 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 212 | 5,604 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 415,938 | 1,340,899–1,340,899 bytes; Estimated |
| 11 | rpvx-m2md-resource.csv | 1,000 | 38,392 | 2,141,542–2,141,542 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 736,395 | 2,366,409–2,366,409 bytes; Estimated |
| 28 | Health_Center_Service_Delivery_and_LookAlike_Sites.csv | 1,000 | 171,083 | Native retention; full count/decoded bytes unavailable |
| 11 | private-production/production-jobs/e9ec1268e482f85d/20261210T013227Z-766e1203/20261210T013227Z-766e… | 1,000 | 22,425 | 2,410,166–2,410,166 bytes; Estimated |
| 11 | psx4-wq38.csv | 1,000 | 22,425 | 2,410,166–2,410,166 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 481,695 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2014thru2018/2014thru2018-050-csv.zip | 3,220 | 1,117,639 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 212 | 5,702 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 640,520 | 2,117,894–2,644,446 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 633,230 | 2,041,007–2,041,007 bytes; Estimated |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 212 | 5,608 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2014thru2018/2014thru2018-050-csv.zip | 212 | 5,677 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 251 | 6,319 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 447,916 | 1,485,265–1,839,079 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 585,715 | 1,884,069–1,884,069 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 799,657 | 2,562,271–2,562,271 bytes; Estimated |
| 57 | 2122migrationdata.zip | 1,000 | 23,161 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 258,872 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 3,220 | 622,662 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 418,450 | 1,380,182–1,684,519 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 270,294 | 870,050–870,050 bytes; Estimated |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 1,000 | 645,012 | 2,059,570–2,059,570 bytes; Estimated |
| 27 | mental-health.csv | 1,000 | 8,777 | 342,875–342,875 bytes; Estimated |
| 2 | cc-est2025-syasex-72.csv | 1,000 | 9,161 | 435,094–435,094 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 212 | 4,701 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 441,826 | 1,421,039–1,421,039 bytes; Estimated |
| 22 | 2015_rpt2.long.csv | 1,000 | 15,702 | 120,258–120,258 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 631,579 | 2,033,340–2,033,340 bytes; Estimated |
| 14 | county-map-2019-2024.csv | 1,000 | 11,817 | 433,725–433,725 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 415,938 | 1,340,899–1,340,899 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 71,541 | 230,790–230,790 bytes; Estimated |
| 4 | tab20_zcta520_county20_natl.txt | 1,000 | 47,149 | 3,288,348–3,288,348 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 70,455 | 227,225–227,225 bytes; Estimated |
| 9 | D176-2025-drug-and-alcohol-annual-01.tsv | 1,000 | 20,193 | 127,960–127,960 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 264,282 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2015thru2019/2015thru2019-050-csv.zip | 3,220 | 628,085 | Native retention; full count/decoded bytes unavailable |
| 21 | 2015 Public Data.zip | 126 | 4,261,648 | 6,833,571–6,833,571 bytes; Estimated |
| 4 | zcta_county_rel_10.txt | 1,000 | 69,741 | 3,131,448–3,131,448 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 1,000 | 273,815 | 902,807–1,106,302 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 148 | 6,391 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 250 | 6,602 | Native retention; full count/decoded bytes unavailable |
| 6 | 2023_Gaz_counties_national.zip | 1,000 | 54,107 | 174,224–174,224 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 22,768 | 702,977–702,977 bytes; Estimated |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 1,000 | 799,657 | 2,562,271–2,562,271 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 258,872 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 3,220 | 622,662 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 270,294 | 870,050–870,050 bytes; Estimated |
| 43 | chas-2018thru2022/2018thru2022-050-csv.zip | 1,000 | 71,205 | 237,313–297,719 bytes; Estimated |
| 48 | SVI_2022_US_COUNTY.csv | 1,000 | 347,798 | 1,093,639–1,093,639 bytes; Estimated |
| 43 | chas-2018thru2022/2018thru2022-050-csv.zip | 1,000 | 70,396 | 234,081–294,155 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 212 | 4,714 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 212 | 4,711 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2014thru2018/2014thru2018-050-csv.zip | 212 | 4,705 | Native retention; full count/decoded bytes unavailable |
| 45 | county_eviction_estimates_2000_2018.csv | 1,000 | 21,401 | 1,289,613–1,289,613 bytes; Estimated |
| 48 | SVI_2016_US_COUNTY.csv | 1,000 | 306,000 | 965,760–965,760 bytes; Estimated |
| 34 | la.series.txt | 1,000 | 17,886 | 534,157–534,157 bytes; Estimated |
| 42 | co2025a.txt | 1,000 | 53,322 | Native retention; full count/decoded bytes unavailable |
| 2 | co-est2020-alldata.csv | 1,000 | 834,382 | 2,653,730–2,653,730 bytes; Estimated |
| 11 | pbkm-d27e.csv | 1,000 | 23,650 | 1,254,594–1,254,594 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 16,162 | 498,180–498,180 bytes; Estimated |
| 11 | p56q-jrxg.csv | 1,000 | 9,266 | 545,428–545,428 bytes; Estimated |
| 45 | county_proprietary_2000_2018.csv | 1,000 | 16,148 | 921,090–921,090 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 104 | 2,195 | 2,195–2,195 bytes; Measured |
| 2 | co-est2019-alldata.csv | 1,000 | 755,901 | 2,403,580–2,403,580 bytes; Estimated |
| 23 | nationwide-drugs-fy21-fy24.csv | 1,000 | 14,321 | 141,079–141,079 bytes; Estimated |
| 22 | 2015_rpt7.long.csv | 438 | 14,674 | 14,674–14,674 bytes; Measured |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 71,541 | 230,790–230,790 bytes; Estimated |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 1,000 | 70,455 | 227,225–227,225 bytes; Estimated |
| 2 | co-est2018-alldata.csv | 1,000 | 677,621 | 2,155,675–2,155,675 bytes; Estimated |
| 54 | county_adjacency2023.txt | 1,000 | 9,147 | 195,190–195,190 bytes; Estimated |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 20 | 5,154 | Native retention; full count/decoded bytes unavailable |
| 2 | co-est2017-alldata.csv | 1,000 | 598,413 | 1,904,206–1,904,206 bytes; Estimated |
| 57 | 2223migrationdata.zip | 408 | 306,544 | 306,544–306,544 bytes; Measured |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 16,839 | 560,700–560,700 bytes; Estimated |
| 2 | co-est2016-alldata.csv | 1,000 | 522,173 | 1,659,079–1,659,079 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 9,875 | 244,246–244,246 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 14,411 | 478,797–478,797 bytes; Estimated |
| 2 | co-est2015-alldata.csv | 1,000 | 442,880 | 1,408,289–1,408,289 bytes; Estimated |
| 23 | nationwide-drugs-fy19-fy22.csv | 1,000 | 14,538 | 145,887–145,887 bytes; Estimated |
| 46 | OR-2019.zip | 86 | 5,962 | 5,962–5,962 bytes; Measured |
| 45 | allstates_monthly_county_2020_2021.csv | 1,000 | 5,983 | 137,602–187,278 bytes; Estimated |
| 43 | chas-2015thru2019/2015thru2019-050-csv.zip | 1,000 | 303,045 | 1,003,624–1,261,070 bytes; Estimated |
| 2 | co-est2025-alldata.csv | 1,000 | 431,199 | 1,370,839–1,370,839 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 86 | 5,430 | 5,430–5,430 bytes; Measured |
| 57 | 2223migrationdata.zip | 435 | 413,570 | Native retention; full count/decoded bytes unavailable |
| 2 | municipios-PRM-EST2020-AGESEX.csv | 1,000 | 308,761 | 355,129–365,826 bytes; Estimated |
| 2 | co-est2024-alldata.csv | 1,000 | 363,153 | 1,155,273–1,155,273 bytes; Estimated |
| 2 | PEP_2015_PEPCUMCHG.ST05.long.csv | 632 | 10,618 | 10,618–10,618 bytes; Measured |
| 57 | 1617migrationdata.zip | 1,000 | 17,485 | 49,596–49,596 bytes; Estimated |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 144 | 2,250 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 36 | 5,209 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2019thru2023/2019thru2023-050-csv.zip | 25 | 2,927 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2013thru2017/2013thru2017-050-csv.zip | 20 | 5,154 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2014thru2018/2014thru2018-050-csv.zip | 37 | 5,206 | Native retention; full count/decoded bytes unavailable |
| 2 | co-est2023-alldata.csv | 1,000 | 282,356 | 898,607–898,607 bytes; Estimated |
| 1 | national_gcn_2014_2020.txt | 1,000 | 43,209 | Native retention; full count/decoded bytes unavailable |
| 12 | 8hzs-zshh.csv | 1,000 | 8,178 | 87,726–87,726 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 20,933 | 244,556–244,556 bytes; Estimated |
| 46 | RI-2024/suspected-drugs.csv | 1,000 | 30,409 | 64,917–64,917 bytes; Estimated |
| 54 | county_adjacency2025.txt | 1,000 | 13,137 | 241,623–241,623 bytes; Estimated |
| 2 | co-est2022-alldata.csv | 1,000 | 202,630 | 645,372–645,372 bytes; Estimated |
| 57 | 2021migrationdata.zip | 2,428 | 43,056 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 25 | 2,928 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 144 | 2,221 | Native retention; full count/decoded bytes unavailable |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 36 | 2,848 | 2,848–2,848 bytes; Measured |
| 39 | cntysnap.csv | 1,000 | 147,429 | 477,638–477,638 bytes; Estimated |
| 59 | native-2024.05.01-0000000.zip | 1 | 65,027 | Native retention; full count/decoded bytes unavailable |
| 14 | county2017.csv | 1,000 | 17,893 | 52,982–52,982 bytes; Estimated |
| 53 | social_capital_county.csv | 1,000 | 132,128 | 409,785–409,785 bytes; Estimated |
| 2 | co-est2021-alldata.csv | 1,000 | 121,477 | 388,359–388,359 bytes; Estimated |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 10,078 | 146,794–146,794 bytes; Estimated |
| 2 | PEP_2018_PEPAGESEX.zip | 79 | 969,144 | 969,144–969,144 bytes; Measured |
| 2 | PEP_2018_PEPAGESEX.zip | 79 | 969,144 | 969,144–969,144 bytes; Measured |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 144 | 2,221 | Native retention; full count/decoded bytes unavailable |
| 43 | chas-2016thru2020/2016thru2020-050-csv.zip | 25 | 2,928 | Native retention; full count/decoded bytes unavailable |
| 2 | PEP_2017_PEPAGESEX.zip | 79 | 880,317 | 880,317–880,317 bytes; Measured |
| 2 | PEP_2017_PEPAGESEX.zip | 79 | 880,317 | 880,317–880,317 bytes; Measured |
| 34 | la.area.txt | 1,000 | 22,594 | 136,800–136,800 bytes; Estimated |
| 2 | prm-est2019-agesex.csv | 936 | 291,567 | 291,567–291,567 bytes; Measured |
| 2 | cc-est2020int-agesex-72.csv | 936 | 301,497 | Native retention; full count/decoded bytes unavailable |
| 2 | PEP_2016_PEPAGESEX.zip | 79 | 791,919 | 791,919–791,919 bytes; Measured |
| 2 | PEP_2016_PEPAGESEX.zip | 79 | 791,919 | 791,919–791,919 bytes; Measured |
| 2 | private-production/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5… | 1,000 | 78,048 | 252,336–266,907 bytes; Estimated |
| 2 | PEP_2015_PEPAGESEX.zip | 79 | 704,924 | 704,924–704,924 bytes; Measured |
| 2 | PEP_2015_PEPAGESEX.zip | 79 | 704,924 | 704,924–704,924 bytes; Measured |
| 21 | table-5-2016.csv | 1,000 | 5,799 | 17,149–17,149 bytes; Estimated |
| 48 | 2022_TEXAS_COUNTY.csv | 254 | 137,811 | 137,811–137,811 bytes; Measured |
| 2 | PEP_2017_PEPAGESEX.zip | 992 | 8,837 | 8,837–8,837 bytes; Measured |
| 1 | national_gcn_2011_2013.txt | 1,000 | 46,231 | Native retention; full count/decoded bytes unavailable |
| 6 | 2025_Gaz_counties_national.zip | 1,000 | 53,496 | 172,213–172,213 bytes; Estimated |
| 48 | 2016_TEXAS_COUNTY.csv | 254 | 115,855 | 115,855–115,855 bytes; Measured |
| 57 | 2021migrationdata.zip | 66 | 118,822 | Native retention; full count/decoded bytes unavailable |
| 8 | regional-report-sections.csv | 198 | 19,475 | 19,475–19,475 bytes; Measured |
| 21 | 2021 Public Data.zip | 453 | 9,619 | 9,619–9,619 bytes; Measured |
| 46 | KY-2017.zip | 12 | 3,241 | 3,241–3,241 bytes; Measured |
| 21 | 2017 Public Data.zip | 432 | 11,295 | 11,295–11,295 bytes; Measured |
| 48 | 2022_GEORGIA_COUNTY.csv | 159 | 106,751 | 106,751–106,751 bytes; Measured |
| 24 | acute-hepatitis-c.csv | 1,000 | 15,687 | 19,100–19,100 bytes; Estimated |
| 48 | 2016_GEORGIA_COUNTY.csv | 159 | 88,008 | 88,008–88,008 bytes; Measured |
| 48 | 2022_VIRGINIA_COUNTY.csv | 133 | 98,377 | 98,377–98,377 bytes; Measured |
| 15 | buprenorphine.csv | 612 | 7,679 | 7,679–7,679 bytes; Measured |
| 48 | 2016_VIRGINIA_COUNTY.csv | 133 | 80,494 | 80,494–80,494 bytes; Measured |
| 48 | 2022_KENTUCKY_COUNTY.csv | 120 | 90,460 | 90,460–90,460 bytes; Measured |
| 57 | 2122migrationdata.zip | 225 | 11,636 | Native retention; full count/decoded bytes unavailable |
| 48 | 2022_MISSOURI_COUNTY.csv | 115 | 89,955 | 89,955–89,955 bytes; Measured |
| 7 | NCHSUR2023_3156.csv | 1,000 | 21,425 | 68,262–79,750 bytes; Estimated |
| 45 | all_sites_monthly_county_2020_2021.csv | 1,000 | 9,571 | 24,932–28,582 bytes; Estimated |
| 48 | 2016_KENTUCKY_COUNTY.csv | 120 | 74,809 | 74,809–74,809 bytes; Measured |
| 21 | 2022 Public Data.zip | 347 | 13,097 | Native retention; full count/decoded bytes unavailable |
| 48 | 2022_NORTHCAROLINA_COUNTY.csv | 100 | 87,956 | 87,956–87,956 bytes; Measured |
| 48 | 2016_MISSOURI_COUNTY.csv | 115 | 74,042 | 74,042–74,042 bytes; Measured |
| 48 | 2022_ILLINOIS_COUNTY.csv | 102 | 86,606 | 86,606–86,606 bytes; Measured |
| 48 | 2022_KANSAS_COUNTY.csv | 105 | 87,115 | 87,115–87,115 bytes; Measured |
| 48 | 2022_IOWA_COUNTY.csv | 99 | 83,934 | 83,934–83,934 bytes; Measured |
| 48 | 2022_TENNESSEE_COUNTY.csv | 95 | 84,772 | 84,772–84,772 bytes; Measured |
| 48 | 2016_NORTHCAROLINA_COUNTY.csv | 100 | 71,044 | 71,044–71,044 bytes; Measured |
| 48 | 2022_INDIANA_COUNTY.csv | 92 | 83,370 | 83,370–83,370 bytes; Measured |
| 48 | 2016_ILLINOIS_COUNTY.csv | 102 | 70,747 | 70,747–70,747 bytes; Measured |
| 48 | 2016_KANSAS_COUNTY.csv | 105 | 71,147 | 71,147–71,147 bytes; Measured |
| 40 | area-rent-notices.csv | 540 | 12,994 | 12,994–12,994 bytes; Measured |
| 40 | area-rent-notices.csv | 540 | 12,994 | 12,994–12,994 bytes; Measured |
| 48 | 2022_OHIO_COUNTY.csv | 88 | 82,157 | 82,157–82,157 bytes; Measured |
| 48 | 2022_NEBRASKA_COUNTY.csv | 93 | 83,274 | 83,274–83,274 bytes; Measured |
| 48 | 2022_MINNESOTA_COUNTY.csv | 87 | 81,874 | 81,874–81,874 bytes; Measured |
| 48 | 2016_IOWA_COUNTY.csv | 99 | 68,673 | 68,673–68,673 bytes; Measured |
| 48 | 2016_TENNESSEE_COUNTY.csv | 95 | 68,832 | 68,832–68,832 bytes; Measured |
| 1 | national_county2020.txt | 1,000 | 13,045 | 42,285–42,285 bytes; Estimated |
| 48 | 2022_MICHIGAN_COUNTY.csv | 83 | 82,071 | 82,071–82,071 bytes; Measured |
| 48 | 2022_MISSISSIPPI_COUNTY.csv | 82 | 82,529 | 82,529–82,529 bytes; Measured |
| 21 | 2022 Public Data.zip | 229 | 17,039 | Native retention; full count/decoded bytes unavailable |
| 21 | 2022 Public Data.zip | 2,339 | 22,113 | Native retention; full count/decoded bytes unavailable |
| 48 | 2016_INDIANA_COUNTY.csv | 92 | 67,755 | 67,755–67,755 bytes; Measured |
| 57 | 2122migrationdata.zip | 260 | 13,506 | Native retention; full count/decoded bytes unavailable |
| 48 | 2016_NEBRASKA_COUNTY.csv | 93 | 67,818 | 67,818–67,818 bytes; Measured |
| 48 | 2022_PUERTORICO_COUNTY.csv | 78 | 77,963 | 77,963–77,963 bytes; Measured |
| 48 | 2016_OHIO_COUNTY.csv | 88 | 66,502 | 66,502–66,502 bytes; Measured |
| 48 | 2016_MINNESOTA_COUNTY.csv | 87 | 66,263 | 66,263–66,263 bytes; Measured |
| 48 | 2022_OKLAHOMA_COUNTY.csv | 77 | 80,602 | 80,602–80,602 bytes; Measured |
| 8 | mixed-location-mentions.csv | 471 | 9,307 | 9,307–9,307 bytes; Measured |
| 48 | 2022_ARKANSAS_COUNTY.csv | 75 | 80,139 | 80,139–80,139 bytes; Measured |
| 48 | 2016_MICHIGAN_COUNTY.csv | 83 | 65,972 | 65,972–65,972 bytes; Measured |
| 48 | 2016_MISSISSIPPI_COUNTY.csv | 82 | 66,122 | 66,122–66,122 bytes; Measured |
| 48 | 2022_WISCONSIN_COUNTY.csv | 72 | 77,363 | 77,363–77,363 bytes; Measured |
| 48 | 2022_FLORIDA_COUNTY.csv | 67 | 79,490 | 79,490–79,490 bytes; Measured |
| 48 | 2022_PENNSYLVANIA_COUNTY.csv | 67 | 77,165 | 77,165–77,165 bytes; Measured |
| 48 | 2016_OKLAHOMA_COUNTY.csv | 77 | 64,541 | 64,541–64,541 bytes; Measured |
| 48 | 2022_ALABAMA_COUNTY.csv | 67 | 77,240 | 77,240–77,240 bytes; Measured |
| 48 | 2016_ARKANSAS_COUNTY.csv | 75 | 64,345 | 64,345–64,345 bytes; Measured |
| 48 | 2022_LOUISIANA_COUNTY.csv | 64 | 76,541 | 76,541–76,541 bytes; Measured |
| 48 | 2018_PUERTORICO_COUNTY.csv | 78 | 63,476 | 63,476–63,476 bytes; Measured |
| 48 | 2016_WISCONSIN_COUNTY.csv | 72 | 63,706 | 63,706–63,706 bytes; Measured |
| 48 | 2022_NEWYORK_COUNTY.csv | 62 | 74,666 | 74,666–74,666 bytes; Measured |
| 48 | 2022_SOUTHDAKOTA_COUNTY.csv | 66 | 75,703 | 75,703–75,703 bytes; Measured |
| 2 | PEP_2018_PEPCUMCHG.ST05.zip | 80 | 10,793 | 10,793–10,793 bytes; Measured |
| 48 | 2022_COLORADO_COUNTY.csv | 64 | 76,854 | 76,854–76,854 bytes; Measured |
| 1 | national_county.txt | 1,000 | 8,768 | 28,447–28,447 bytes; Estimated |
| 48 | 2022_CALIFORNIA_COUNTY.csv | 58 | 75,805 | 75,805–75,805 bytes; Measured |
| 48 | 2016_PENNSYLVANIA_COUNTY.csv | 67 | 62,884 | 62,884–62,884 bytes; Measured |
| 48 | 2016_FLORIDA_COUNTY.csv | 67 | 64,493 | 64,493–64,493 bytes; Measured |
| 48 | 2016_ALABAMA_COUNTY.csv | 67 | 63,017 | 63,017–63,017 bytes; Measured |
| 48 | 2016_LOUISIANA_COUNTY.csv | 64 | 61,892 | 61,892–61,892 bytes; Measured |
| 48 | 2016_SOUTHDAKOTA_COUNTY.csv | 66 | 61,793 | 61,793–61,793 bytes; Measured |
| 48 | 2016_COLORADO_COUNTY.csv | 64 | 62,574 | 62,574–62,574 bytes; Measured |
| 48 | 2016_NEWYORK_COUNTY.csv | 62 | 60,546 | 60,546–60,546 bytes; Measured |
| 48 | 2022_WESTVIRGINIA_COUNTY.csv | 55 | 70,500 | 70,500–70,500 bytes; Measured |
| 48 | 2016_CALIFORNIA_COUNTY.csv | 58 | 60,930 | 60,930–60,930 bytes; Measured |
| 48 | 2022_MONTANA_COUNTY.csv | 56 | 71,179 | 71,179–71,179 bytes; Measured |
| 48 | 2022_NORTHDAKOTA_COUNTY.csv | 53 | 69,988 | 69,988–69,988 bytes; Measured |
| 48 | 2016_WESTVIRGINIA_COUNTY.csv | 55 | 57,359 | 57,359–57,359 bytes; Measured |
| 48 | 2016_MONTANA_COUNTY.csv | 56 | 57,648 | 57,648–57,648 bytes; Measured |
| 48 | 2022_SOUTHCAROLINA_COUNTY.csv | 46 | 68,619 | 68,619–68,619 bytes; Measured |
| 18 | private-production/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5… | 101 | 59,545 | 59,545–59,545 bytes; Measured |
| 48 | 2016_NORTHDAKOTA_COUNTY.csv | 53 | 56,604 | 56,604–56,604 bytes; Measured |
| 48 | 2022_IDAHO_COUNTY.csv | 44 | 68,099 | 68,099–68,099 bytes; Measured |
| 48 | 2016_SOUTHCAROLINA_COUNTY.csv | 46 | 55,225 | 55,225–55,225 bytes; Measured |
| 21 | 2022 Public Data.zip | 67 | 6,852 | Native retention; full count/decoded bytes unavailable |
| 21 | 2022 Public Data.zip | 67 | 6,852 | Native retention; full count/decoded bytes unavailable |
| 21 | 2022 Public Data.zip | 67 | 8,339 | Native retention; full count/decoded bytes unavailable |
| 48 | 2022_WASHINGTON_COUNTY.csv | 39 | 66,531 | 66,531–66,531 bytes; Measured |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 87 | 26,077 | 26,077–26,077 bytes; Measured |
| 48 | 2016_IDAHO_COUNTY.csv | 44 | 54,876 | 54,876–54,876 bytes; Measured |
| 21 | 2019 Public Data.zip | 449 | 10,462 | 10,462–10,462 bytes; Measured |
| 48 | 2022_OREGON_COUNTY.csv | 36 | 65,353 | 65,353–65,353 bytes; Measured |
| 48 | 2016_WASHINGTON_COUNTY.csv | 39 | 53,579 | 53,579–53,579 bytes; Measured |
| 61 | county-to-climdivs.txt | 1,000 | 9,020 | Native retention; full count/decoded bytes unavailable |
| 48 | 2022_NEWMEXICO_COUNTY.csv | 33 | 64,454 | 64,454–64,454 bytes; Measured |
| 48 | 2016_OREGON_COUNTY.csv | 36 | 52,563 | 52,563–52,563 bytes; Measured |
| 48 | 2022_ALASKA_COUNTY.csv | 30 | 63,148 | 63,148–63,148 bytes; Measured |
| 48 | 2016_NEWMEXICO_COUNTY.csv | 33 | 51,939 | 51,939–51,939 bytes; Measured |
| 21 | 2022 Public Data.zip | 84 | 10,457 | Native retention; full count/decoded bytes unavailable |
| 48 | 2022_UTAH_COUNTY.csv | 29 | 61,851 | 61,851–61,851 bytes; Measured |
| 21 | 2019 Public Data.zip | 268 | 14,706 | 14,706–14,706 bytes; Measured |
| 21 | 2015 Public Data.zip | 443 | 21,439 | 21,439–21,439 bytes; Measured |
| 48 | 2016_ALASKA_COUNTY.csv | 29 | 50,178 | 50,178–50,178 bytes; Measured |
| 48 | 2022_MARYLAND_COUNTY.csv | 24 | 59,485 | 59,485–59,485 bytes; Measured |
| 48 | 2016_UTAH_COUNTY.csv | 29 | 49,732 | 49,732–49,732 bytes; Measured |
| 42 | 2025islandareas.txt | 81 | 13,021 | Native retention; full count/decoded bytes unavailable |
| 48 | 2022_WYOMING_COUNTY.csv | 23 | 58,866 | 58,866–58,866 bytes; Measured |
| 48 | 2016_MARYLAND_COUNTY.csv | 24 | 47,883 | 47,883–47,883 bytes; Measured |
| 48 | 2022_NEWJERSEY_COUNTY.csv | 21 | 57,907 | 57,907–57,907 bytes; Measured |
| 48 | 2016_WYOMING_COUNTY.csv | 23 | 47,372 | 47,372–47,372 bytes; Measured |
| 21 | 2016 Public Data.zip | 202 | 3,995 | 3,995–3,995 bytes; Measured |
| 21 | 2009 Public Data.zip | 193 | 3,619 | 3,619–3,619 bytes; Measured |
| 48 | 2016_NEWJERSEY_COUNTY.csv | 21 | 46,373 | 46,373–46,373 bytes; Measured |
| 48 | 2022_NEVADA_COUNTY.csv | 17 | 57,533 | 57,533–57,533 bytes; Measured |
| 21 | 2015 Public Data.zip | 263 | 24,394 | 24,394–24,394 bytes; Measured |
| 48 | 2022_MAINE_COUNTY.csv | 16 | 55,451 | 55,451–55,451 bytes; Measured |
| 48 | 2022_ARIZONA_COUNTY.csv | 15 | 56,054 | 56,054–56,054 bytes; Measured |
| 48 | 2022_MASSACHUSETTS_COUNTY.csv | 14 | 55,628 | 55,628–55,628 bytes; Measured |
| 48 | 2016_NEVADA_COUNTY.csv | 17 | 46,113 | 46,113–46,113 bytes; Measured |
| 48 | 2022_VERMONT_COUNTY.csv | 14 | 55,215 | 55,215–55,215 bytes; Measured |
| 48 | 2016_MAINE_COUNTY.csv | 16 | 44,651 | 44,651–44,651 bytes; Measured |
| 48 | 2016_ARIZONA_COUNTY.csv | 15 | 45,098 | 45,098–45,098 bytes; Measured |
| 1 | ct_cou_to_cousub_crosswalk.txt | 174 | 9,342 | Native retention; full count/decoded bytes unavailable |
| 48 | 2016_MASSACHUSETTS_COUNTY.csv | 14 | 44,604 | 44,604–44,604 bytes; Measured |
| 48 | 2016_VERMONT_COUNTY.csv | 14 | 44,281 | 44,281–44,281 bytes; Measured |
| 21 | 2022 Public Data.zip | 89 | 5,752 | Native retention; full count/decoded bytes unavailable |
| 44 | dc-household-and-person-totals.csv | 72 | 7,020 | 7,020–7,020 bytes; Measured |
| 48 | 2022_NEWHAMPSHIRE_COUNTY.csv | 10 | 53,864 | 53,864–53,864 bytes; Measured |
| 21 | 2012 Public Data.zip | 26 | 15,918 | 15,918–15,918 bytes; Measured |
| 48 | 2022_CONNECTICUT_COUNTY.csv | 9 | 53,428 | 53,428–53,428 bytes; Measured |
| 48 | 2016_NEWHAMPSHIRE_COUNTY.csv | 10 | 43,161 | 43,161–43,161 bytes; Measured |
| 21 | 2013 Public Data.zip | 205 | 4,823 | 4,823–4,823 bytes; Measured |
| 21 | 2018 Public Data.zip | 186 | 4,460 | 4,460–4,460 bytes; Measured |
| 48 | 2016_CONNECTICUT_COUNTY.csv | 8 | 42,023 | 42,023–42,023 bytes; Measured |
| 2 | PRM-EST2020.csv | 79 | 12,943 | 12,943–12,943 bytes; Measured |
| 2 | PEP_2018_PEPANNRES.zip | 79 | 11,630 | 11,630–11,630 bytes; Measured |
| 2 | PEP_2018_PEPANNRES.zip | 79 | 11,630 | 11,630–11,630 bytes; Measured |
| 48 | 2022_RHODEISLAND_COUNTY.csv | 5 | 50,281 | 50,281–50,281 bytes; Measured |
| 48 | 2020_RHODEISLAND_COUNTY.csv | 5 | 50,169 | 50,169–50,169 bytes; Measured |
| 48 | 2022_HAWAII_COUNTY.csv | 5 | 50,315 | 50,315–50,315 bytes; Measured |
| 48 | 2020_HAWAII_COUNTY.csv | 5 | 50,167 | 50,167–50,167 bytes; Measured |
| 2 | PEP_2017_PEPANNRES.zip | 79 | 10,809 | 10,809–10,809 bytes; Measured |
| 2 | PEP_2017_PEPANNRES.zip | 79 | 10,809 | 10,809–10,809 bytes; Measured |
| 2 | PEP_2016_PEPANNRES.zip | 79 | 9,994 | 9,994–9,994 bytes; Measured |
| 2 | PEP_2016_PEPANNRES.zip | 79 | 9,994 | 9,994–9,994 bytes; Measured |
| 21 | 2007 Public Data.zip | 193 | 10,283 | 10,283–10,283 bytes; Measured |
| 21 | 2007 Public Data.zip | 193 | 10,283 | 10,283–10,283 bytes; Measured |
| 2 | PEP_2015_PEPANNRES.zip | 79 | 9,192 | 9,192–9,192 bytes; Measured |
| 2 | PEP_2015_PEPANNRES.zip | 79 | 9,192 | 9,192–9,192 bytes; Measured |
| 48 | 2016_RHODEISLAND_COUNTY.csv | 5 | 40,189 | 40,189–40,189 bytes; Measured |
| 48 | 2018_RHODEISLAND_COUNTY.csv | 5 | 39,221 | 39,221–39,221 bytes; Measured |
| 48 | 2016_HAWAII_COUNTY.csv | 5 | 40,094 | 40,094–40,094 bytes; Measured |
| 48 | 2018_HAWAII_COUNTY.csv | 5 | 39,092 | 39,092–39,092 bytes; Measured |
| 48 | 2022_DELAWARE_COUNTY.csv | 3 | 48,540 | 48,540–48,540 bytes; Measured |
| 48 | 2020_DELAWARE_COUNTY.csv | 3 | 48,517 | 48,517–48,517 bytes; Measured |
| 34 | private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/fi… | 10 | 8,106 | 8,106–8,106 bytes; Measured |
| 48 | 2016_DELAWARE_COUNTY.csv | 3 | 38,742 | 38,742–38,742 bytes; Measured |
| 48 | 2018_DELAWARE_COUNTY.csv | 3 | 37,858 | 37,858–37,858 bytes; Measured |
| 21 | 2019 Public Data.zip | 183 | 4,210 | 4,210–4,210 bytes; Measured |
| 21 | 2019 Public Data.zip | 183 | 4,210 | 4,210–4,210 bytes; Measured |
| 51 | sources-president.csv | 51 | 4,436 | 4,436–4,436 bytes; Measured |
| 48 | 2020_DISTRICTOFCOLUMBIA_COUNTY.csv | 1 | 47,415 | 47,415–47,415 bytes; Measured |
| 21 | 2020 Public Data.zip | 79 | 4,828 | 4,828–4,828 bytes; Measured |
| 21 | 2020 Public Data.zip | 79 | 4,828 | 4,828–4,828 bytes; Measured |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 59 | 4,790 | 4,790–4,790 bytes; Measured |
| 48 | 2016_DISTRICTOFCOLUMBIA_COUNTY.csv | 1 | 37,737 | 37,737–37,737 bytes; Measured |
| 21 | 2013 Public Data.zip | 28 | 15,022 | 15,022–15,022 bytes; Measured |
| 34 | la.state_region_division.txt | 53 | 1,829 | 1,829–1,829 bytes; Measured |
| 34 | private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/fi… | 2 | 9,926 | 9,926–9,926 bytes; Measured |
| 34 | private-production/recovery/old-research-worktrees-20261204T135333Z-0ab42e79/row_34_08a83762ceb4/fi… | 2 | 6,244 | 6,244–6,244 bytes; Measured |
| 46 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 12 | 3,237 | 3,237–3,237 bytes; Measured |
| 42 | 2024puertoricoCBSA.txt | 10 | 9,693 | Native retention; full count/decoded bytes unavailable |
| 21 | NOTICE.txt | 0 | 2,213 | 2,213–2,213 bytes; Measured |
| 34 | la.period | 13 | 1,754 | 1,754–1,754 bytes; Measured |
| 34 | la.seasonal | 2 | 1,305 | 1,305–1,305 bytes; Measured |
| 1 | all-geocodes-v2015.xlsx | 1,000 | 12,497 | 549,427–678,353 bytes; Estimated |
| 1 | all-geocodes-v2021.xlsx | 1,000 | 13,808 | 605,795–804,245 bytes; Estimated |
| 1 | ct_cou_to_cousub_crosswalk.xlsx | 174 | 12,814 | Native retention; full count/decoded bytes unavailable |
| 2 | prm-est2020int-pop-72.xlsx | 89 | 48,198 | 48,198–48,198 bytes; Measured |
| 2 | prm-est2020int-pop-72.xlsx | 89 | 48,198 | 48,198–48,198 bytes; Measured |
| 2 | prm-est2024-pop.xlsx | 89 | 24,072 | 24,072–24,072 bytes; Measured |
| 2 | prm-est2024-pop.xlsx | 89 | 24,072 | 24,072–24,072 bytes; Measured |
| 2 | prm-est2022-chg.xlsx | 91 | 16,086 | 16,086–16,086 bytes; Measured |
| 2 | prm-est2020int-pop-72.long.csv.gz | 948 | 13,723 | 13,723–13,723 bytes; Measured |
| 2 | co-est2020int-pop.xlsx | 1,000 | 117,819 | 282,008–282,008 bytes; Measured |
| 2 | co-est2020int-pop.xlsx | 3,154 | 282,008 | 282,008–282,008 bytes; Measured |
| 2 | prm-est2021-pop.xlsx | 88 | 4,872 | 4,872–4,872 bytes; Measured |
| 2 | prm-est2019-cumchg.xlsx | 91 | 9,230 | 9,230–9,230 bytes; Measured |
| 2 | prm-est2022-pop.xlsx | 88 | 5,875 | 5,875–5,875 bytes; Measured |
| 2 | cc-est2019-agesex-23.long.csv.gz | 1,000 | 14,010 | 244,970–293,302 bytes; Estimated |
| 2 | prm-est2023-chg.xlsx | 92 | 18,020 | 18,020–18,020 bytes; Measured |
| 2 | prm-est2025-chg.xlsx | 92 | 21,769 | 21,769–21,769 bytes; Measured |
| 2 | prm-est2023-pop.xlsx | 89 | 6,892 | 6,892–6,892 bytes; Measured |
| 2 | prm-est2021-chg.xlsx | 91 | 14,216 | 14,216–14,216 bytes; Measured |
| 2 | cc-est2023-syasex-33.long.csv.gz | 1,000 | 13,473 | 174,219–206,340 bytes; Estimated |
| 2 | prm-est2024-chg.xlsx | 92 | 19,884 | 19,884–19,884 bytes; Measured |
| 2 | PRM-EST2020.long.csv.gz | 1,000 | 15,408 | 20,451–23,073 bytes; Estimated |
| 2 | prm-est2025-pop.xlsx | 89 | 8,885 | 8,885–8,885 bytes; Measured |
| 2 | prm-est2019-annres.xlsx | 88 | 13,849 | 13,849–13,849 bytes; Measured |
| 2 | municipios-2020-agesex-definitions.json | 94 | 1,562 | 1,562–1,562 bytes; Measured |
| 3 | worksheet-notes.json | 6 | 7,045 | Native retention; full count/decoded bytes unavailable |
| 3 | 2020-03-memberships.csv.gz | 1,000 | 7,717 | 177,453–220,264 bytes; Estimated |
| 3 | 2023-07_list1_2023.xlsx | 1,000 | 24,418 | 47,162–57,710 bytes; Estimated |
| 5 | cart-boundary-rosters.json | 393 | 2,667 | 2,667–2,667 bytes; Measured |
| 5 | cart-2020-offset-0216.json | 67 | 3,553 | 3,553–4,727 bytes; Estimated |
| 5 | cart-2016-offset-0240.csv.gz | 1,000 | 550,200 | 174,961–1,082,320 bytes; Estimated |
| 5 | cart-2016-offset-0288.csv.gz | 1,632 | 179,971 | 179,971–179,971 bytes; Measured |
| 5 | cart-2020-offset-0216.json | 6 | 438,072 | 1,214,184–2,333,056 bytes; Estimated |
| 5 | cart-2021-offset-0384.json | 1 | 57,328 | 57,328–57,328 bytes; Measured |
| 7 | NCHSURCodes2013-Past-Version.xlsx | 1,000 | 25,119 | 81,528–92,648 bytes; Estimated |
| 7 | classifications-2013.csv.gz | 1,000 | 8,748 | 249,665–301,755 bytes; Estimated |
| 9 | monthly-tables/D176-2018-synthetic-other-than-methadone-monthly-09.json | 2 | 1,063 | 1,063–1,063 bytes; Measured |
| 14 | county-opioid-dispensing.original.json | 1,000 | 11,367 | 214,745–307,122 bytes; Estimated |
| 14 | county-opioid-dispensing.original.json | 1 | 4,475 | 4,475–4,475 bytes; Estimated |
| 18 | private-production/production-jobs/e9ec1268e482f85d/20261209T232920Z-5be5a609/20261209T232920Z-5be5… | 1,000 | 243,566 | 30,445,750–37,854,125 bytes; Estimated |
| 21 | archive-members.json | 11 | 1,214 | 1,214–1,214 bytes; Measured |
| 24 | county-hiv-map-selectors-original.json | 1,000 | 22,231 | 82,008–94,918 bytes; Estimated |
| 24 | county-hiv-map-original.json | 12 | 2,796 | 2,796–3,716 bytes; Estimated |
| 24 | acute-hepatitis-c-2021.json | 58 | 8,270 | Native retention; full count/decoded bytes unavailable |
| 27 | private-production/execution/e9ec1268e482f85d/workflows/substancenet-first-2025-12/row27-final-targ… | 1,000 | 9,932 | 76,457–88,510 bytes; Estimated |
| 27 | D_BCD_HPSA_H1_FederalRegister.xlsx | 1,000 | 9,991 | 77,387–90,234 bytes; Estimated |
| 27 | historical-evidence/reports/final-pass.json | 4 | 1,124 | 1,124–1,124 bytes; Measured |
| 27 | historical-evidence/reports/replay-candidates.json | 11 | 7,213 | 7,213–7,213 bytes; Measured |
| 27 | historical-evidence/20240929030341/D_BCD_HPSA_H1_FederalRegister.xlsx | 1,000 | 9,932 | 76,457–88,510 bytes; Estimated |
| 27 | historical-evidence/reports/final-pass.json | 8 | 12,341 | 12,341–12,341 bytes; Measured |
| 28 | 2024-05-31/Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx | 899 | 126,303 | 2,503,240–3,137,496 bytes; Estimated |
| 28 | 2022-01-21/dictionary.csv.gz | 67 | 6,811 | 6,811–6,811 bytes; Measured |
| 28 | 2024-05-31/Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx | 63 | 2,579 | 2,579–2,579 bytes; Measured |
| 28 | 2022-01-21/Health_Center_Service_Delivery_and_LookAlike_Sites.xlsx | 832 | 131,719 | 2,497,000–3,153,684 bytes; Estimated |
| 29 | address-tables/qies/2017-10-01/part-003.csv.gz | 1,000 | 240,679 | 11,068,517–13,511,618 bytes; Estimated |
| 29 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-29/package/packag… | 60 | 8,373 | 8,373–8,373 bytes; Measured |
| 29 | address-tables/clia/part-006.csv.gz | 1,000 | 114,963 | 11,883,060–13,633,899 bytes; Estimated |
| 29 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-29/qies-2025-01-0… | 473 | 5,127 | 5,127–5,127 bytes; Measured |
| 29 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-29/requests/page-… | 1 | 5,206 | 5,206–5,206 bytes; Measured |
| 29 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-29/qies-2025-01-0… | 59 | 12,594 | 12,594–12,594 bytes; Measured |
| 29 | address-tables/iqies/2024-01-01/part-001.csv.gz | 1,000 | 108,073 | 4,199,538–4,966,311 bytes; Estimated |
| 29 | address-tables/iqies/part-001.csv.gz | 1,000 | 133,219 | 3,146,555–3,800,709 bytes; Estimated |
| 29 | address-tables/iqies/2025-04-01/part-001.csv.gz | 1,000 | 116,601 | 3,711,187–4,537,617 bytes; Estimated |
| 34 | county-44.csv.gz | 1,000 | 16,145 | 137,748–179,248 bytes; Estimated |
| 34 | county-11.csv.gz | 1,912 | 29,371 | 29,371–29,371 bytes; Measured |
| 36 | companions/MA.csv.gz | 1,000 | 14,777 | 276,350–310,722 bytes; Estimated |
| 36 | itable/cainc30-income-maintenance.geo-layout.csv.gz | 1,000 | 14,741 | 47,316–53,009 bytes; Estimated |
| 36 | companions/MIC-layout.csv.gz | 1,000 | 4,966 | 63,149–90,512 bytes; Estimated |
| 36 | itable/cainc1-personal-income.json | 6 | 20,558 | 21,150–290,540 bytes; Estimated |
| 36 | itable/cainc30-unemployment-insurance.json | 7 | 170,924 | 170,924–170,924 bytes; Measured |
| 37 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-37/est25all.txt.t… | 1 | 6,702 | 6,702–6,702 bytes; Measured |
| 40 | FY2017_4050_FMR.xlsx | 1,000 | 67,043 | 320,949–360,726 bytes; Estimated |
| 40 | FY26_FMRs.xlsx | 1,000 | 41,195 | 197,146–222,148 bytes; Estimated |
| 40 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 15 | 2,261 | 2,261–2,261 bytes; Measured |
| 40 | FY26_FMRs.xlsx | 15 | 2,261 | 2,261–2,261 bytes; Measured |
| 40 | FY19_4050_FMRs.xlsx | 1,000 | 57,068 | 273,218–308,405 bytes; Estimated |
| 40 | FY22_FMRs.xlsx | 1,000 | 39,275 | 188,033–209,980 bytes; Estimated |
| 40 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 67,043 | 320,949–360,726 bytes; Estimated |
| 40 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 39,275 | 188,033–209,980 bytes; Estimated |
| 40 | private-production/production-jobs/e9ec1268e482f85d/20261210T035626Z-e35f6cf5/20261210T035626Z-e35f… | 1,000 | 57,068 | 273,218–308,405 bytes; Estimated |
| 40 | FY25_FMRs.xlsx | 15 | 2,265 | 2,265–2,265 bytes; Measured |
| 41 | hpi_at_county.xlsx | 1,000 | 25,870 | 2,750,702–3,154,695 bytes; Estimated |
| 41 | workbook-notes.json | 5 | 4,765 | Native retention; full count/decoded bytes unavailable |
| 41 | workbook-notes.json | 5 | 4,765 | Native retention; full count/decoded bytes unavailable |
| 43 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-43/2018thru2022/p… | 3 | 5,137 | 5,137–5,137 bytes; Measured |
| 43 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-43/2019thru2023/p… | 3 | 5,141 | 5,141–5,141 bytes; Measured |
| 43 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-43/2018thru2022/2… | 1 | 1,698 | 1,698–1,698 bytes; Measured |
| 43 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-43/2018thru2022/2… | 1 | 6,781 | 6,781–6,781 bytes; Measured |
| 43 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-43/2017thru2021/v… | 1 | 8,542 | 8,542–8,542 bytes; Measured |
| 43 | object-ids.json | 1,000 | 2,891 | 9,942–10,609 bytes; Estimated |
| 43 | counties-0050.json | 39 | 3,041 | 3,041–4,315 bytes; Estimated |
| 43 | counties-0050.json | 16 | 548,641 | 643,406–1,929,069 bytes; Estimated |
| 43 | counties-0600.json | 50 | 741,906 | 741,906–741,906 bytes; Measured |
| 47 | 2012-2016/tx/0076/e.csv.gz | 254 | 229,976 | 229,976–229,976 bytes; Measured |
| 47 | 2012-2016/tx/0056/e.csv.gz | 254 | 172,570 | 172,570–172,570 bytes; Measured |
| 47 | 2012-2016/tx/0074/e.csv.gz | 254 | 47,389 | 47,389–47,389 bytes; Measured |
| 47 | 2012-2016/tx/0028/e.csv.gz | 254 | 216,196 | 216,196–216,196 bytes; Measured |
| 47 | 2012-2016/tx/0055/e.csv.gz | 254 | 205,844 | 205,844–205,844 bytes; Measured |
| 47 | 2012-2016/tx/0064/e.csv.gz | 254 | 154,659 | 154,659–154,659 bytes; Measured |
| 47 | 2012-2016/tx/0015/e.csv.gz | 254 | 118,211 | 118,211–118,211 bytes; Measured |
| 47 | 2012-2016/batches/ia-id-il-in-ks-ky-la-ma-md-me-mi-mn-mo-ms-mt-nc-nd-ne-nh-nj-nm-nv-ny-oh-ok-or-pa-… | 122 | 1,285 | 1,285–1,285 bytes; Measured |
| 47 | 2012-2016/tx/0053/e.csv.gz | 254 | 246,658 | 246,658–246,658 bytes; Measured |
| 47 | 2012-2016/tx/0044/e.csv.gz | 254 | 107,991 | 107,991–107,991 bytes; Measured |
| 47 | 2012-2016/tx/0080/e.csv.gz | 254 | 224,682 | 224,682–224,682 bytes; Measured |
| 47 | 2012-2016/tx/0111/e.csv.gz | 254 | 172,545 | 172,545–172,545 bytes; Measured |
| 47 | native-originals/2019/reading.json | 3 | 8,489 | Native retention; full count/decoded bytes unavailable |
| 47 | native-originals/2022/reading.json | 3 | 7,986 | Native retention; full count/decoded bytes unavailable |
| 47 | 2012-2016/tx/0040/e.csv.gz | 254 | 201,784 | 201,784–201,784 bytes; Measured |
| 47 | 2012-2016/tx/0120/e.csv.gz | 254 | 23,311 | 23,311–23,311 bytes; Measured |
| 47 | 2012-2016/tx/0043/e.csv.gz | 254 | 252,731 | 252,731–252,731 bytes; Measured |
| 47 | 2012-2016/tx/0110/e.csv.gz | 254 | 197,554 | 197,554–197,554 bytes; Measured |
| 47 | 2012-2016/tx/0079/e.csv.gz | 254 | 129,666 | 129,666–129,666 bytes; Measured |
| 47 | 2012-2016/tx/0027/e.csv.gz | 254 | 209,219 | 209,219–209,219 bytes; Measured |
| 47 | 2012-2016/tx/0023/e.csv.gz | 254 | 241,192 | 241,192–241,192 bytes; Measured |
| 47 | 2012-2016/tx/0035/e.csv.gz | 254 | 173,496 | 173,496–173,496 bytes; Measured |
| 47 | 2012-2016/tx/0058/e.csv.gz | 254 | 254,843 | 254,843–254,843 bytes; Measured |
| 47 | 2012-2016/tx/0066/e.csv.gz | 254 | 110,939 | 110,939–110,939 bytes; Measured |
| 47 | 2012-2016/tx/0041/e.csv.gz | 254 | 253,422 | 253,422–253,422 bytes; Measured |
| 47 | 2012-2016/tx/0063/e.csv.gz | 254 | 224,600 | 224,600–224,600 bytes; Measured |
| 47 | 2012-2016/tx/0105/e.csv.gz | 254 | 259,509 | 259,509–259,509 bytes; Measured |
| 47 | 2012-2016/tx/0034/e.csv.gz | 254 | 181,388 | 181,388–181,388 bytes; Measured |
| 47 | 2012-2016/tx/0021/e.csv.gz | 254 | 134,641 | 134,641–134,641 bytes; Measured |
| 47 | 2012-2016/tx/0068/e.csv.gz | 254 | 161,680 | 161,680–161,680 bytes; Measured |
| 47 | 2012-2016/tx/0118/e.csv.gz | 254 | 19,278 | 19,278–19,278 bytes; Measured |
| 47 | 2012-2016/tx/0119/e.csv.gz | 254 | 91,218 | 91,218–91,218 bytes; Measured |
| 47 | 2012-2016/tx/0003/e.csv.gz | 254 | 124,814 | 124,814–124,814 bytes; Measured |
| 47 | 2012-2016/tx/0113/e.csv.gz | 254 | 4,010 | 4,010–4,010 bytes; Measured |
| 47 | 2012-2016/tx/0083/e.csv.gz | 254 | 234,264 | 234,264–234,264 bytes; Measured |
| 47 | 2012-2016/tx/0122/e.csv.gz | 254 | 80,253 | 80,253–80,253 bytes; Measured |
| 47 | 2012-2016/tx/0067/e.csv.gz | 254 | 184,305 | 184,305–184,305 bytes; Measured |
| 47 | 2012-2016/tx/0075/e.csv.gz | 254 | 133,598 | 133,598–133,598 bytes; Measured |
| 47 | 2012-2016/tx/0114/e.csv.gz | 254 | 226,415 | 226,415–226,415 bytes; Measured |
| 47 | 2012-2016/tx/0115/e.csv.gz | 254 | 227,404 | 227,404–227,404 bytes; Measured |
| 47 | 2012-2016/tx/0109/e.csv.gz | 254 | 244,127 | 244,127–244,127 bytes; Measured |
| 47 | 2012-2016/tx/0081/e.csv.gz | 254 | 201,567 | 201,567–201,567 bytes; Measured |
| 47 | 2012-2016/tx/0007/e.csv.gz | 254 | 84,408 | 84,408–84,408 bytes; Measured |
| 47 | 2012-2016/tx/0117/e.csv.gz | 254 | 256,331 | 256,331–256,331 bytes; Measured |
| 47 | 2012-2016/tx/0096/m.csv.gz | 254 | 12,983 | 12,983–12,983 bytes; Measured |
| 47 | 2012-2016/tx/0072/e.csv.gz | 254 | 151,148 | 151,148–151,148 bytes; Measured |
| 47 | 2012-2016/tx/0010/m.csv.gz | 254 | 116,327 | 116,327–116,327 bytes; Measured |
| 47 | 2012-2016/tx/0008/e.csv.gz | 254 | 195,593 | 195,593–195,593 bytes; Measured |
| 47 | 2012-2016/tx/0084/e.csv.gz | 254 | 233,326 | 233,326–233,326 bytes; Measured |
| 47 | 2012-2016/tx/0054/e.csv.gz | 254 | 227,313 | 227,313–227,313 bytes; Measured |
| 47 | 2012-2016/tx/0009/e.csv.gz | 254 | 93,752 | 93,752–93,752 bytes; Measured |
| 47 | 2012-2016/tx/0025/e.csv.gz | 254 | 192,283 | 192,283–192,283 bytes; Measured |
| 47 | 2012-2016/tx/0059/e.csv.gz | 254 | 178,922 | 178,922–178,922 bytes; Measured |
| 47 | 2012-2016/tx/0024/e.csv.gz | 254 | 166,533 | 166,533–166,533 bytes; Measured |
| 47 | 2012-2016/tx/0121/e.csv.gz | 254 | 294,796 | 294,796–294,796 bytes; Measured |
| 47 | 2012-2016/tx/0033/e.csv.gz | 254 | 89,866 | 89,866–89,866 bytes; Measured |
| 47 | 2012-2016/tx/0051/e.csv.gz | 254 | 204,352 | 204,352–204,352 bytes; Measured |
| 47 | 2012-2016/tx/0026/e.csv.gz | 254 | 190,719 | 190,719–190,719 bytes; Measured |
| 47 | 2012-2016/tx/0107/e.csv.gz | 254 | 172,075 | 172,075–172,075 bytes; Measured |
| 47 | 2012-2016/tx/0065/e.csv.gz | 254 | 181,022 | 181,022–181,022 bytes; Measured |
| 47 | 2012-2016/tx/0047/e.csv.gz | 254 | 134,571 | 134,571–134,571 bytes; Measured |
| 47 | 2012-2016/tx/0112/e.csv.gz | 254 | 174,723 | 174,723–174,723 bytes; Measured |
| 47 | 2012-2016/tx/0082/e.csv.gz | 254 | 236,663 | 236,663–236,663 bytes; Measured |
| 47 | 2012-2016/batches/ia-id-il-in-ks-ky-la-ma-md-me-mi-mn-mo-ms-mt-nc-nd-ne-nh-nj-nm-nv-ny-oh-ok-or-pa-… | 1,000 | 2,158 | Native retention; full count/decoded bytes unavailable |
| 47 | 2012-2016/tx/0078/e.csv.gz | 254 | 259,301 | 259,301–259,301 bytes; Measured |
| 47 | 2012-2016/tx/0001/e.csv.gz | 254 | 5,373 | 5,373–5,373 bytes; Measured |
| 47 | 2012-2016/tx/0031/e.csv.gz | 254 | 150,334 | 150,334–150,334 bytes; Measured |
| 47 | 2012-2016/tx/0077/e.csv.gz | 254 | 186,872 | 186,872–186,872 bytes; Measured |
| 47 | 2012-2016/tx/0116/e.csv.gz | 254 | 248,364 | 248,364–248,364 bytes; Measured |
| 47 | 2012-2016/tx/0005/e.csv.gz | 254 | 52,199 | 52,199–52,199 bytes; Measured |
| 47 | 2012-2016/tx/0037/e.csv.gz | 254 | 164,950 | 164,950–164,950 bytes; Measured |
| 47 | 2012-2016/tx/0060/e.csv.gz | 254 | 180,872 | 180,872–180,872 bytes; Measured |
| 47 | 2012-2016/tx/geography.csv.gz | 254 | 18,459 | 18,459–18,459 bytes; Measured |
| 49 | documentation-2023.json | 37 | 4,014 | Native retention; full count/decoded bytes unavailable |
| 49 | documentation-2013.json | 33 | 3,718 | Native retention; full count/decoded bytes unavailable |
| 49 | 2023-rural-urban-continuum-codes.xlsx | 39 | 3,416 | 3,416–3,416 bytes; Measured |
| 49 | 2023-rural-urban-continuum-codes.xlsx | 1,000 | 19,517 | 64,717–71,707 bytes; Estimated |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 54 | 27,762 | 27,762–27,762 bytes; Measured |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 942 | 267,860 | 903,112–1,026,820 bytes; Estimated |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 1,000 | 52,403 | 168,829–205,467 bytes; Estimated |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 1,000 | 89,710 | 285,495–302,447 bytes; Estimated |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 52 | 62,437 | 62,437–62,437 bytes; Measured |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 48 | 36,756 | 36,756–36,756 bytes; Measured |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 1,000 | 49,775 | 160,830–191,799 bytes; Estimated |
| 52 | Social Capital Project Social Capital Index Data.xlsx | 52 | 44,516 | 44,516–44,516 bytes; Measured |
| 56 | county-flows/2019-JT00.json | 100 | 6,630 | 6,630–6,630 bytes; Measured |
| 56 | county-flows/2019-JT00.json | 10 | 1,091 | 1,091–1,091 bytes; Measured |
| 56 | private-production/execution/e9ec1268e482f85d/collection-finish/first-2025-12/row-56/package/packag… | 2 | 4,084 | 4,084–4,084 bytes; Measured |
| 58 | county-to-county-2010-2014-previous-residence-sort.xlsx | 1,000 | 78,770 | 196,284–267,143 bytes; Estimated |
| 58 | county-to-county-2015-2019-ins-outs-nets-gross.xlsx | 1,000 | 26,381 | 95,800–134,077 bytes; Estimated |
| 58 | county-to-county-2015-2019-previous-residence-sort.xlsx | 1,000 | 65,061 | 154,890–201,098 bytes; Estimated |
| 58 | county-to-county-by-age-2011-2015-previous-residence-sort.xlsx | 1,000 | 79,236 | 754,351–974,759 bytes; Estimated |

Convenience samples support the stated scenarios, not statistical confidence intervals. The catalog records row-count provenance, partition assumptions and all measurement exceptions.

## Material limitations and decisions

- The original four-source baseline is not identified in the available explicit owner instructions or retained specifications (1 linked findings.) Next: Name the existing four source rows in an answer or baseline_rows setting; existing explicit choices are reused and no new baseline is selected Owner decision required.
- Rows 18, 47, 59: 252 fields have no extracted definition; source dictionary references and native names are retained. (3 linked findings.) Next: Resolve meanings from the specific retained dictionary; no data-row scan can establish an undocumented meaning.
- 2894 source-assigned private objects are retained without completed publication registration (1 linked findings.) Next: Reconcile their authoritative and recovery locations before choosing dispositions
- Rows 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 61: 63 source-qualified field definitions have no supported meaning in the retained documentation read by this census. (51 linked findings.) Next: Resolve the specific field definitions from retained publisher dictionaries; leave unsupported meanings explicit.
- Rows 47: 2020-2024/shared/table-catalog.json: field/type description is inferred from targeted inspection; an authoritative schema was not retained in the linked metadata. (1 linked findings.) Next: Use the retained publisher dictionary when available; preserve the inferred scope and potential unseen variants.
- Rows 47, 59: 799 described tables have no recorded exact row count. Physical sizes remain measured/recorded; no full row-count pass was required. (2 linked findings.) Next: Use retained counts/footer metadata for estimates; keep any unsupported exact count unknown.
- 16176 retained objects have unresolved storage roles (1 linked findings.) Next: Resolve roles from saved provenance receipts
- Rows 18, 47, 59: 168 fields lack a declared logical type; native storage representation is retained. (3 linked findings.) Next: Use declared types or explicitly scoped type inference; do not claim a sampled type is exhaustive.
- Rows 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 27, 28, 29, 32, 33, 34, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 48, 49, 51, 52, 53, 54, 55, 56, 57, 58, 61: 14 payload objects lack sufficient provenance to classify them as originals versus derivatives. (49 linked findings.) Next: Resolve roles from existing generation/acquisition receipts; omit them from claimed exact original-byte totals until resolved.
- Rows 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 21, 22, 23, 24, 27, 28, 29, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 48, 49, 50, 51, 52, 53, 54, 55, 57, 58, 61: 15 described tables have no complete recorded or measured row count; bounded prefixes are not full counts. (49 linked findings.) Next: Use existing complete receipts/footer counts where available; do not scale a prefix count into an exact total.

## Future snapshots and proposed dispositions

Unchanged objects can be shared by reference. Revised objects require storage at their actual replacement unit, while retained older snapshots continue to reference their earlier objects. A small record change does not imply a small new file.

| Update scenario | Conditional additional payload |
|---|---|
| All source objects unchanged and reusable | 0 known bytes |
| One largest known physical object replaced; older object retained | 12,370,801,169 known bytes |
| Every acquired object replaced; older snapshot retained | 193,380,079,131 known bytes |

The disposition catalog preserves originals, interpretation material, existing outputs and unregistered recovery work. Multiple identical locations are candidates for review after authoritative and recovery copies are selected. No files were deleted, relocated or rewritten by this census.

Repository path changes must update manifests, catalog references and historical mappings together. Working-tree reductions do not imply equivalent reductions in Git history. Build/retention choices remain proposed decisions.

## Evidence and reproduction

The manifest records the input snapshot/revision, execution settings and machine-readable catalog components. Each measurement carries its scope, evidence, method and date. Recorded acquisition and validation receipts are reused; no release-to-release comparison or repeat-download audit was performed.
