# SubstanceNet census

Snapshot: **first-2025-12**. Census result: **complete_with_limitations**.
Input revision: 4fc09ddef7a693a4480c91a5747d6f4d13827484.
Run: 20261212T184143Z-census-1f19819f. Report generated: 2026-12-12T18:49:07.219040+00:00.

Available census records cover **55/55 selected sources**, **66,605 asset records**, **7,663 native table/partition records**, and **9,452 source-qualified field records**.
Asset records include provenance and multiple representations. Field slots are not a count of distinct scientific concepts, and table row counts are not summed into a global unique-observation count.

Collection dispositions: Complete: 15; Complete with limitations: 39; Excluded from first version: 1.

[Catalog and evidence manifest](MANIFEST.json) · [Progress](PROGRESS.md) · [Metadata checkpoint](METADATA_CHECKPOINT.md)

All selected source rows are represented. Evidence limitations remain explicit.

## Storage

| Quantity | Known subtotal and unresolved contribution |
|---|---|
| Distinct acquired originals | 107,050,297,506 bytes (99.698 GiB); 15,591 further registered objects have unresolved original/derived classification |
| Registered retained objects | 190,994,465,709 bytes (177.877 GiB) |
| Existing derived objects | 22,270,562,271 bytes (20.741 GiB) |
| Interpretation/provenance objects | 811,663,194 bytes (0.756 GiB) |
| Registered objects with unresolved role | 8,914,109,545 bytes (8.302 GiB) |
| Cataloged physical locations | 192,283,161,197 bytes + 0 locations without a supported size |

The reference-native package reuses the registered objects and their catalog. It retains originals and existing derived representations separately; it is not a claim that their observations have been merged into one analytical master. Its archival package shares those same objects; adding both totals would double-count them. Unregistered private outputs remain physical inventory pending reconciliation. Git objects and decoded working space are not inferred from registered compressed sizes.

### Candidate representations

| Candidate | Scope | Size |
|---|---|---|
| Reference-native master | Retain every acquired object with explicit identities and interpretation metadata | 191,781,877,897 known bytes + 0 unresolved object sizes |
| Reference-native master plus measured encodings | Add only the lossless string-column Parquet encodings actually probed; retain originals | 8,832,060–9,201,487 additional conditional bytes across 8 encoded assets |

No complete master was constructed. The optional encoding scenario does not extrapolate one source's compression to other sources. A material unknown remains an explicit unknown rather than an invented finite upper bound.

## Contributions by source

Standalone sizes include shared objects. Removal bytes count only objects that no other selected source references. Adding or removing a source from a scientific dataset can have further coverage and alignment consequences that require an explicit construction.

| Row | Source | Assets | Tables | Schema fields | Known retained bytes | Bytes removed with source | Unknown sizes |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crossw… | 66 | 35 | 82 | 45,243,106 | 45,243,106 | 0 |
| 2 | Census county population estimates | 1,352 | 945 | 1,768 | 6,295,744,818 | 6,295,744,818 | 0 |
| 3 | OMB metropolitan and micropolitan delineation files | 34 | 9 | 35 | 16,572,254 | 16,572,254 | 0 |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | 118 | 40 | 97 | 377,753,425 | 377,753,425 | 0 |
| 5 | HUD Continuum of Care boundary files | 424 | 166 | 73 | 1,819,874,468 | 1,819,874,468 | 0 |
| 6 | Census Gazetteer county file | 24 | 2 | 12 | 4,308,130 | 4,308,130 | 0 |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | 9 | 5 | 30 | 651,661 | 651,661 | 0 |
| 8 | HIDTA county designations | 43 | 0 | 0 | 7,644,337 | 7,644,337 | 0 |
| 9 | CDC WONDER multiple cause of death | 2,275 | 0 | 0 | 468,629,946 | 468,629,946 | 0 |
| 10 | CDC provisional county overdose counts | 9 | 0 | 0 | 51,594,624 | 51,594,624 | 0 |
| 11 | NCHS model-based county overdose rates | 46 | 0 | 0 | 56,822,828 | 56,822,828 | 0 |
| 12 | CDC provisional overdose counts by drug class | 10 | 0 | 0 | 24,004,916 | 24,004,916 | 0 |
| 13 | NCHS provisional COVID-19 deaths by county | 15 | 0 | 0 | 139,122,943 | 139,122,943 | 0 |
| 14 | CDC opioid dispensing rates | 21 | 0 | 0 | 13,630,288 | 13,630,288 | 0 |
| 15 | CDC buprenorphine and naloxone dispensing rates | 9 | 0 | 0 | 317,789 | 317,789 | 0 |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | 21 | 0 | 0 | 77,438,804 | 77,438,804 | 0 |
| 17 | CMS Medicaid opioid prescribing rates by geography | 21 | 0 | 0 | 89,010,675 | 89,010,675 | 0 |
| 18 | CMS Medicare Part D prescribers | 150 | 103 | 84 | 7,850,291,429 | 7,850,291,429 | 0 |
| 21 | DEA NFLIS-Drug public data | 50 | 0 | 0 | 26,887,915 | 26,887,915 | 0 |
| 22 | DEA ARCOS retail drug summary reports | 237 | 0 | 0 | 170,000,779 | 170,000,779 | 0 |
| 23 | CBP nationwide drug seizures | 19 | 0 | 0 | 7,487,772 | 7,487,772 | 0 |
| 24 | CDC AtlasPlus | 25 | 0 | 0 | 12,757,730 | 12,757,730 | 0 |
| 26 | CMS NPPES provider registry | 266 | 0 | 0 | 0 | 0 | 0 |
| 27 | HRSA shortage area designations | 101 | 4 | 20 | 18,727,572 | 18,727,572 | 0 |
| 28 | HRSA health center sites | 34 | 16 | 197 | 50,367,945 | 50,367,945 | 0 |
| 29 | CMS Provider of Services file | 991 | 828 | 1,402 | 9,351,613,110 | 9,351,613,110 | 0 |
| 32 | CDC PLACES | 30 | 12 | 35 | 514,039,684 | 514,039,684 | 0 |
| 33 | Census Small Area Health Insurance Estimates | 85 | 24 | 37 | 853,159,339 | 853,159,339 | 0 |
| 34 | BLS Local Area Unemployment Statistics | 79 | 54 | 24 | 448,567,630 | 448,567,630 | 0 |
| 35 | BLS Quarterly Census of Employment and Wages | 1,147 | 600 | 130 | 11,213,861,195 | 11,213,861,195 | 0 |
| 36 | BEA county personal income | 220 | 130 | 91 | 171,412,763 | 171,412,763 | 0 |
| 37 | Census Small Area Income and Poverty Estimates | 63 | 1 | 4 | 36,353,965 | 36,353,965 | 0 |
| 38 | Census County Business Patterns | 148 | 0 | 0 | 1,369,216,007 | 1,369,216,007 | 0 |
| 39 | Census SNAP recipient estimates | 10 | 0 | 0 | 4,286,168 | 4,286,168 | 0 |
| 40 | HUD Fair Market Rents | 361 | 0 | 0 | 17,768,112 | 17,768,112 | 0 |
| 41 | FHFA House Price Index | 6 | 0 | 0 | 11,035,789 | 11,035,789 | 0 |
| 42 | Census Building Permits Survey | 40 | 0 | 0 | 9,780,140 | 9,780,140 | 0 |
| 43 | HUD Comprehensive Housing Affordability Strategy | 511 | 96 | 4,940 | 678,418,388 | 678,418,388 | 0 |
| 44 | HUD Point-in-Time counts | 7,007 | 0 | 0 | 673,261,615 | 673,261,615 | 0 |
| 45 | Eviction Lab | 40 | 5 | 2 | 18,592,928 | 18,592,928 | 0 |
| 46 | FBI Crime Data Explorer | 1,955 | 0 | 0 | 8,473,202,165 | 8,473,202,165 | 0 |
| 47 | ACS 5-year county tables | 21,675 | 6 | 53 | 84,662,059,763 | 84,662,059,763 | 0 |
| 48 | CDC Social Vulnerability Index | 437 | 0 | 0 | 45,805,122 | 45,805,122 | 0 |
| 49 | USDA rural-urban continuum codes | 11 | 0 | 0 | 821,093 | 821,093 | 0 |
| 50 | FCC broadband data | 36 | 24 | 36 | 17,191,362,669 | 17,191,362,669 | 0 |
| 51 | MIT Election Lab county presidential returns | 9 | 0 | 0 | 10,500,306 | 10,500,306 | 0 |
| 52 | Joint Economic Committee social capital index | 6 | 0 | 0 | 5,952,827 | 5,952,827 | 0 |
| 53 | Opportunity Insights Social Capital Atlas | 10 | 0 | 0 | 1,811,318 | 1,811,318 | 0 |
| 54 | Census county adjacency file | 15 | 8 | 19 | 6,023,837 | 6,023,837 | 0 |
| 55 | ACS county-to-county commuting flows | 29 | 17 | 41 | 105,459,321 | 105,459,321 | 0 |
| 56 | LEHD origin-destination files | 18,440 | 3,896 | 13 | 34,457,215,656 | 34,457,215,656 | 0 |
| 57 | IRS county-to-county migration | 35 | 56 | 193 | 153,760,177 | 153,760,177 | 0 |
| 58 | ACS county-to-county migration flows | 845 | 580 | 31 | 1,906,117,869 | 1,906,117,869 | 0 |
| 59 | FHWA National Highway System | 6,958 | 0 | 0 | 615,264,094 | 615,264,094 | 0 |
| 61 | NOAA county climate series (nClimDiv) | 27 | 1 | 3 | 362,856,505 | 362,856,505 | 0 |

### Four-source reference

The original four-source construction was not identified from an explicit available specification. That decision remains open. Collection and source-removal views cover the available source records identified above; baseline-addition results remain unresolved rather than guessed.

## Relationships and coverage

| Identifier family | Sources | State |
|---|---|---|
| census_zcta | 4, 47 | Conditional; cardinality and joint coverage unmeasured |
| county_code_candidate | 1, 33, 54, 57 | Conditional; cardinality and joint coverage unmeasured |
| county_name_candidate | 1, 2, 4, 33, 47, 54 | Conditional; cardinality and joint coverage unmeasured |
| geographic_identifier_unresolved | 2, 4, 43, 47 | Conditional; cardinality and joint coverage unmeasured |
| postal_zip | 18, 28 | Conditional; cardinality and joint coverage unmeasured |
| provider_npi | 18 | Conditional; cardinality and joint coverage unmeasured |
| state_code_candidate | 1, 33, 57 | Conditional; cardinality and joint coverage unmeasured |

Every source has an assessment in the relationship catalog. A shared field name does not establish a shared meaning. County/ZIP/ZCTA namespaces, geography vintage, pooled periods, populations and denominators remain explicit conditions. Native observation coverage and evidence are attached to each table.

## Representation measurements

Attempted 8 new probes; completed 8. Charged input allowance: 10,486,560 bytes. Elapsed probe time: 1.8 seconds.

| Row | Asset | Sample records | Encoded sample bytes | Full-table scenario |
|---:|---|---:|---:|---|
| 2 | cc-est2023-syasex-28.csv | 10,000 | 48,742 | 148,290–201,011 bytes; Estimated |
| 7 | NCHSUR2023_3156.csv | 3,156 | 57,340 | 57,340–57,340 bytes; Measured |
| 29 | address-tables/clia/part-006.csv.gz | 10,000 | 718,516 | 7,430,904–7,707,777 bytes; Estimated |
| 5 | cart-2016-offset-0240.csv.gz | 1,632 | 651,110 | 651,110–651,110 bytes; Measured |
| 36 | companions/MA.csv.gz | 10,000 | 98,606 | 177,570–192,161 bytes; Estimated |
| 34 | county-44.csv.gz | 9,560 | 104,675 | 104,675–104,675 bytes; Measured |
| 2 | cc-est2019-agesex-23.long.csv.gz | 10,000 | 75,073 | 130,731–141,085 bytes; Estimated |
| 7 | classifications-2013.csv.gz | 10,000 | 46,241 | 131,440–146,328 bytes; Estimated |

Convenience samples support the stated scenarios, not statistical confidence intervals. The catalog records row-count provenance, partition assumptions and all measurement exceptions.

## Material limitations and decisions

- The original four-source baseline is not identified by an explicit available specification Next: Provide the existing baseline specification or four source row identities; its source-set storage comparison will then be computed without historical reconstruction
- 2894 private production objects are outside the registered master-size subtotal Next: Reconcile source ownership, registration and recovery value using the physical inventory before choosing a disposition
- 15591 registered objects have unresolved original/derived/documentation classification Next: Resolve roles from saved provenance receipts; their known bytes are retained but not silently counted as originals
- Row 1: 14 payload objects lack sufficient provenance to classify them as originals versus derivatives. Next: Resolve roles from existing generation/acquisition receipts; omit them from claimed exact original-byte totals until resolved.
- Row 1: 31 described tables have no complete recorded or measured row count; bounded prefixes are not full counts. Next: Use existing complete receipts/footer counts where available; do not scale a prefix count into an exact total.
- Row 1: ct_cou_to_cousub_crosswalk.txt: Shared profile read allowance exhausted; retained metadata remains available Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 1: 82 source-qualified field definitions have no supported meaning in the retained documentation read by this census. Next: Resolve the specific field definitions from retained publisher dictionaries; leave unsupported meanings explicit.
- Row 2: PEP_2016_PEPCUMCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 2: PEP_2018_PEPANNCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 2: PEP_2015_PEPCUMCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 2: 1,740 source-qualified field definitions have no supported meaning in the retained documentation read by this census. Next: Resolve the specific field definitions from retained publisher dictionaries; leave unsupported meanings explicit.
- Row 2: PEP_2015_PEPANNCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 2: PEP_2017_PEPANNCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 2: 624 payload objects lack sufficient provenance to classify them as originals versus derivatives. Next: Resolve roles from existing generation/acquisition receipts; omit them from claimed exact original-byte totals until resolved.
- Row 2: 706 described tables have no complete recorded or measured row count; bounded prefixes are not full counts. Next: Use existing complete receipts/footer counts where available; do not scale a prefix count into an exact total.
- Row 2: PEP_2016_PEPANNCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 2: PEP_2017_PEPCUMCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 2: PEP_2018_PEPCUMCHG.ST05.zip: Shared profile allowance exhausted before archive directory Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 3: 35 source-qualified field definitions have no supported meaning in the retained documentation read by this census. Next: Resolve the specific field definitions from retained publisher dictionaries; leave unsupported meanings explicit.
- Row 3: 2015-07_list1.xls: No bounded native reader for xls; retained object and documentation are inventoried Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 3: 2018-09_list1_Sep_2018.xls: No bounded native reader for xls; retained object and documentation are inventoried Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 3: 2 described tables have no complete recorded or measured row count; bounded prefixes are not full counts. Next: Use existing complete receipts/footer counts where available; do not scale a prefix count into an exact total.
- Row 3: 2018-04_list1.xls: No bounded native reader for xls; retained object and documentation are inventoried Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 3: 2017-08_list1.xls: No bounded native reader for xls; retained object and documentation are inventoried Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 3: 2020-03_list1_2020.xls: No bounded native reader for xls; retained object and documentation are inventoried Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 3: 8 payload objects lack sufficient provenance to classify them as originals versus derivatives. Next: Resolve roles from existing generation/acquisition receipts; omit them from claimed exact original-byte totals until resolved.
- Row 4: hud-zip-county-2023q1.json: JSON object exceeds the bounded prefix read; use its existing recorded schema/reader Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 4: hud-zip-county-2022q2.json: JSON object exceeds the bounded prefix read; use its existing recorded schema/reader Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 4: hud-zip-county-2017q1.json: JSON object exceeds the bounded prefix read; use its existing recorded schema/reader Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- Row 4: hud-zip-county-2023q3.json: JSON object exceeds the bounded prefix read; use its existing recorded schema/reader Next: Use the retained metadata or a targeted format-specific read; preserve the remaining unknown explicitly.
- The machine-readable decision/issue register contains all 30,932 findings. The first 30 are shown here.

## Future snapshots and proposed dispositions

Unchanged objects can be shared by reference. Revised objects require storage at their actual replacement unit, while retained older snapshots continue to reference their earlier objects. A small record change does not imply a small new file.

| Update scenario | Conditional additional payload |
|---|---|
| All source objects unchanged and reusable | 0 known bytes |
| One largest known physical object replaced; older object retained | 12,370,801,169 known bytes |
| Every acquired object replaced; older snapshot retained | 190,994,465,709 known bytes |

The disposition catalog preserves originals, interpretation material, existing outputs and unregistered recovery work. Multiple identical locations are candidates for review after authoritative and recovery copies are selected. No files were deleted, relocated or rewritten by this census.

Repository path changes must update manifests, catalog references and historical mappings together. Working-tree reductions do not imply equivalent reductions in Git history. Build/retention choices remain proposed decisions.

## Evidence and reproduction

The manifest records the input snapshot/revision, execution settings and machine-readable catalog components. Each measurement carries its scope, evidence, method and date. Recorded acquisition and validation receipts are reused; no release-to-release comparison or repeat-download audit was performed.
