# Census metadata checkpoint

Snapshot: first-2025-12. Source records: 55; census metadata assessed: 55; census metadata pending: 0.
Tables/partitions: 120,794. Schema variants: 6,056. Schema-field entries: 245,467.

This checkpoint fixes the acquired inventory and available native structure. Identifier-family links are conditional; no joint cohort or analytical join is asserted.

[Machine-readable component index](METADATA_MANIFEST.json)

## Source inventory

| Row | Source | Collection state | Assets | Tables | Fields |
|---:|---|---|---:|---:|---:|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Complete with limitations | 66 | 36 | 116 |
| 2 | Census county population estimates | Complete with limitations | 1,352 | 984 | 2,039 |
| 3 | OMB metropolitan and micropolitan delineation files | Complete | 34 | 19 | 65 |
| 4 | HUD-USPS ZIP Code Crosswalk and Census ZCTA relationship files | Complete with limitations | 118 | 76 | 104 |
| 5 | HUD Continuum of Care boundary files | Complete with limitations | 424 | 558 | 180 |
| 6 | Census Gazetteer county file | Complete | 24 | 12 | 24 |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Complete | 9 | 5 | 30 |
| 8 | HIDTA county designations | Complete with limitations | 43 | 5 | 31 |
| 9 | CDC WONDER multiple cause of death | Complete with limitations | 2,275 | 1,749 | 47 |
| 10 | CDC provisional county overdose counts | Complete with limitations | 9 | 2 | 30 |
| 11 | NCHS model-based county overdose rates | Complete with limitations | 46 | 15 | 90 |
| 12 | CDC provisional overdose counts by drug class | Complete | 10 | 4 | 70 |
| 13 | NCHS provisional COVID-19 deaths by county | Complete | 15 | 7 | 27 |
| 14 | CDC opioid dispensing rates | Complete with limitations | 21 | 6 | 61 |
| 15 | CDC buprenorphine and naloxone dispensing rates | Complete with limitations | 9 | 8 | 60 |
| 16 | CMS Medicare Part D opioid prescribing rates by geography | Complete with limitations | 21 | 13 | 40 |
| 17 | CMS Medicaid opioid prescribing rates by geography | Complete with limitations | 21 | 13 | 34 |
| 18 | CMS Medicare Part D prescribers | Complete with limitations | 150 | 122 | 252 |
| 21 | DEA NFLIS-Drug public data | Complete with limitations | 50 | 108 | 17,799 |
| 22 | DEA ARCOS retail drug summary reports | Complete with limitations | 237 | 69 | 2,369 |
| 23 | CBP nationwide drug seizures | Complete | 19 | 8 | 23 |
| 24 | CDC AtlasPlus | Complete with limitations | 25 | 14 | 81 |
| 26 | CMS NPPES provider registry | Excluded from first version | 266 | 0 | 0 |
| 27 | HRSA shortage area designations | Complete with limitations | 101 | 26 | 97 |
| 28 | HRSA health center sites | Complete with limitations | 34 | 18 | 253 |
| 29 | CMS Provider of Services file | Complete with limitations | 991 | 953 | 1,416 |
| 32 | CDC PLACES | Complete | 30 | 12 | 313 |
| 33 | Census Small Area Health Insurance Estimates | Complete with limitations | 85 | 48 | 63 |
| 34 | BLS Local Area Unemployment Statistics | Complete with limitations | 79 | 67 | 81 |
| 35 | BLS Quarterly Census of Employment and Wages | Complete with limitations | 1,147 | 40,499 | 168 |
| 36 | BEA county personal income | Complete with limitations | 220 | 200 | 226 |
| 37 | Census Small Area Income and Poverty Estimates | Complete with limitations | 63 | 32 | 163 |
| 38 | Census County Business Patterns | Complete | 148 | 125 | 117 |
| 39 | Census SNAP recipient estimates | Complete with limitations | 10 | 3 | 83 |
| 40 | HUD Fair Market Rents | Complete with limitations | 361 | 47 | 183 |
| 41 | FHFA House Price Index | Complete with limitations | 6 | 3 | 34 |
| 42 | Census Building Permits Survey | Complete with limitations | 40 | 19 | 111 |
| 43 | HUD Comprehensive Housing Affordability Strategy | Complete with limitations | 511 | 1,165 | 21,714 |
| 44 | HUD Point-in-Time counts | Complete with limitations | 7,007 | 12 | 549 |
| 45 | Eviction Lab | Complete with limitations | 40 | 22 | 87 |
| 46 | FBI Crime Data Explorer | Complete with limitations | 1,955 | 36,823 | 957 |
| 47 | ACS 5-year county tables | Complete with limitations | 21,675 | 15,980 | 187,467 |
| 48 | CDC Social Vulnerability Index | Complete with limitations | 437 | 216 | 636 |
| 49 | USDA rural-urban continuum codes | Complete | 11 | 10 | 49 |
| 50 | FCC broadband data | Complete with limitations | 36 | 3,356 | 1,722 |
| 51 | MIT Election Lab county presidential returns | Complete | 9 | 3 | 30 |
| 52 | Joint Economic Committee social capital index | Complete | 6 | 10 | 515 |
| 53 | Opportunity Insights Social Capital Atlas | Complete | 10 | 2 | 62 |
| 54 | Census county adjacency file | Complete | 15 | 9 | 23 |
| 55 | ACS county-to-county commuting flows | Complete | 29 | 17 | 41 |
| 56 | LEHD origin-destination files | Complete with limitations | 18,440 | 10,164 | 88 |
| 57 | IRS county-to-county migration | Complete with limitations | 35 | 1,696 | 797 |
| 58 | ACS county-to-county migration flows | Complete with limitations | 845 | 1,830 | 308 |
| 59 | FHWA National Highway System | Complete | 6,958 | 3,582 | 3,494 |
| 61 | NOAA county climate series (nClimDiv) | Complete with limitations | 27 | 12 | 48 |

## Next measurements

The finite plan contains 537 source/format/type-layout/grain groups covering 76,355 native tables. A useful compatible-layout group receives one representative measurement, reusing prior results; refinement follows observed density instability or failure to fit a complete record. Multiple partitions alone do not trigger another probe. Existing typed/native structures outside this conversion retain their recorded representation. Resource exhaustion leaves unfinished work pending.

[Complete measurement plan](MEASUREMENT_PLAN.json)

```json
{
  "max_bytes": 5630853120,
  "max_seconds": 322200.0,
  "max_samples": 1074,
  "per_file_bytes": 2097152,
  "max_records": 1000,
  "refinement_bytes": 8388608,
  "refinement_records": 4000,
  "temporary_peak_bytes": 67108864,
  "python": "/home/substancenet/substancenet-parquet/bin/python",
  "temporary_directory": "/mnt/substancenet_data/census/e9ec1268e482f85d/first-2025-12/representation-probes",
  "reserve_bytes": 5000000000
}
```

Recorded metadata issues: 158. Full evidence is retained in the metadata issue catalog.
