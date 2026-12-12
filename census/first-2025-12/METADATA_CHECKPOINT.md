# Census metadata checkpoint

Snapshot: first-2025-12. Sources assessed for inventory/native metadata: 55.
Tables/partitions: 7,663. Schema variants: 234. Schema-field entries: 9,452.

This checkpoint fixes the acquired inventory and available native structure. Identifier-family links are conditional; no joint cohort or analytical join is asserted.

[Machine-readable component index](METADATA_MANIFEST.json)

## Source inventory

| Row | Source | Collection state | Assets | Tables | Fields |
|---:|---|---|---:|---:|---:|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | 66 | 35 | 82 |
| 2 | Census county population estimates | Complete with limitations | 1,352 | 945 | 1,768 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | 34 | 9 | 35 |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | 118 | 40 | 97 |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | 424 | 166 | 73 |
| 6 | Census Gazetteer county file | Complete | 24 | 2 | 12 |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | 9 | 5 | 30 |
| 8 | HIDTA county designations | Complete with limitations | 43 | 0 | 0 |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | 2,275 | 0 | 0 |
| 10 | CDC provisional county overdose counts | Complete with limitations | 9 | 0 | 0 |
| 11 | NCHS model-based county overdose rates | Complete with limitations | 46 | 0 | 0 |
| 12 | CDC provisional overdose counts by drug class | Complete | 10 | 0 | 0 |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | 15 | 0 | 0 |
| 14 | CDC opioid dispensing rates | Complete with limitations | 21 | 0 | 0 |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | 9 | 0 | 0 |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | 21 | 0 | 0 |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | 21 | 0 | 0 |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | 150 | 103 | 84 |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | 50 | 0 | 0 |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | 237 | 0 | 0 |
| 23 | CBP nationwide drug seizures | Complete | 19 | 0 | 0 |
| 24 | CDC AtlasPlus | Complete with limitations | 25 | 0 | 0 |
| 26 | CMS NPPES provider registry | Excluded from first version | 266 | 0 | 0 |
| 27 | HRSA shortage area designations | Complete with limitations | 101 | 4 | 20 |
| 28 | HRSA health center sites | Complete with limitations | 34 | 16 | 197 |
| 29 | CMS Provider of Services file | Complete with limitations | 991 | 828 | 1,402 |
| 32 | CDC PLACES | Complete | 30 | 12 | 35 |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | 85 | 24 | 37 |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | 79 | 54 | 24 |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | 1,147 | 600 | 130 |
| 36 | BEA county personal income | Complete with limitations | 220 | 130 | 91 |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | 63 | 1 | 4 |
| 38 | Census County Business Patterns | Complete | 148 | 0 | 0 |
| 39 | Census SNAP recipient estimates | Complete with limitations | 10 | 0 | 0 |
| 40 | HUD Fair Market Rents | Complete with limitations | 361 | 0 | 0 |
| 41 | FHFA House Price Index | Complete with limitations | 6 | 0 | 0 |
| 42 | Census Building Permits Survey | Complete with limitations | 40 | 0 | 0 |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | 511 | 96 | 4,940 |
| 44 | HUD Point-in-Time counts | Complete with limitations | 7,007 | 0 | 0 |
| 45 | Eviction Lab | Complete with limitations | 40 | 5 | 2 |
| 46 | FBI Crime Data Explorer | Complete with limitations | 1,955 | 0 | 0 |
| 47 | ACS 5-year county tables | Complete with limitations | 21,675 | 6 | 53 |
| 48 | CDC Social Vulnerability Index | Complete with limitations | 437 | 0 | 0 |
| 49 | USDA rural-urban continuum codes | Complete | 11 | 0 | 0 |
| 50 | FCC broadband data | Complete with limitations | 36 | 24 | 36 |
| 51 | MIT Election Lab county presidential returns | Complete | 9 | 0 | 0 |
| 52 | Joint Economic Committee social capital index | Complete | 6 | 0 | 0 |
| 53 | Opportunity Insights Social Capital Atlas | Complete | 10 | 0 | 0 |
| 54 | Census county adjacency file | Complete | 15 | 8 | 19 |
| 55 | ACS county-to-county commuting flows | Complete | 29 | 17 | 41 |
| 56 | LEHD origin-destination files | Complete with limitations | 18,440 | 3,896 | 13 |
| 57 | IRS county-to-county migration | Complete with limitations | 35 | 56 | 193 |
| 58 | ACS county-to-county migration flows | Complete with limitations | 845 | 580 | 31 |
| 59 | FHWA National Highway System | Complete | 6,958 | 0 | 0 |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | 27 | 1 | 3 |

## Next measurements

Compute source contributions and recorded storage totals. Measure only eligible local delimited tables within the following finite representation-probe allowance. No collection is reopened.

```json
{
  "max_bytes": 134217728,
  "per_file_bytes": 16777216,
  "max_records": 10000,
  "max_samples": 8,
  "max_seconds": 1800,
  "temporary_directory": "/mnt/substancenet_data/census/e9ec1268e482f85d/first-2025-12/representation-probes",
  "python": "/home/substancenet/substancenet-parquet/bin/python"
}
```

Recorded metadata issues: 30,929. Full evidence is retained in the metadata issue catalog.
