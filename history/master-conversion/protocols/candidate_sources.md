# SubstanceNet candidate sources

This file is part of `protocols/dataset_specification.md`. It is the input to the access test. It is not the fixed source list. Do not edit it.

- **October** rows come from the SubstanceNet Project Specification of 2026-10-07. The code in parentheses is that document's notebook code.
- **New** rows were added on 2026-12-02.
- **Checked 2026-12-02** means the source's own page or its data.gov record was opened on that date while this list was drafted. Those rows carry a link.
- **Not checked** means the row rests on recall.
- Every note is a lead and not a fact. The access test verifies each one.

## Geography

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 1 | Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk | Every county code and the vintages in which it exists | County | Per vintage | October (g1) | |
| 2 | Census county population estimates | Population, with every vintage kept | County | Annual | October (g2) | Suggested extension: the files with age, sex, and race detail. |
| 3 | OMB metropolitan and micropolitan delineation files | County-to-metro membership | County | 2018, 2020, 2023 | October (g3) | |
| 4 | [HUD-USPS ZIP Code Crosswalk](https://www.huduser.gov/portal/dataset/uspszip-api.html) and Census ZCTA relationship files | ZIP-to-county allocation ratios | ZIP and county | Quarterly (HUD). 2010 and 2020 (Census) | October (g4) | Checked 2026-12-02. The HUD API needs an account and a token. |
| 5 | HUD Continuum of Care boundary files | Continuum of Care areas, overlaid on counties | Continuum of Care | Annual | October (g5) | |
| 6 | Census Gazetteer county file | Centroid coordinates and land area | County | Per vintage | New | Not checked. It gives distances between counties and population density. |
| 7 | NCHS Urban-Rural Classification Scheme for Counties | Six-level urbanization class | County | 2013 and 2023 | New | Not checked. CDC reports overdose trends by this scheme. |
| 8 | HIDTA county designations | Counties designated as High Intensity Drug Trafficking Areas | County | Static, with designation dates | New | Not checked. |

## Deaths

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 9 | [CDC WONDER multiple cause of death](https://wonder.cdc.gov/datause.html) | Overdose deaths by drug type | County | Monthly or annual | October (o1) | Checked 2026-12-02. County data come only through the web form. The terms bar publishing counts of nine or fewer, and CDC extends its restrictions to re-use. The terms table sends this source to Luke. Suggested extension: alcohol-induced deaths and suicides through the same route. |
| 10 | [CDC provisional county overdose counts](https://www.cdc.gov/nchs/nvss/vsrr/prov-county-drug-overdose.htm) | 12-month-ending overdose deaths, with no drug type | County | Monthly | October (o2) | Checked 2026-12-02. Open API. Listed as a U.S. government work. Last modified 2026-10-14. The October document said the series starts in 2020. A 2025 copy of the metadata lists coverage from January 2015. |
| 11 | [NCHS model-based county overdose rates](https://www.cdc.gov/nchs/data-visualization/drug-poisoning-mortality/index.htm) | Smoothed overdose death rates | County | Annual, 2003 to 2021 | October (o3) | Checked 2026-12-02. Still posted. It ends in 2021. |
| 12 | [CDC provisional overdose counts by drug class](https://www.cdc.gov/nchs/nvss/vsrr/drug-overdose-data.htm) | 12-month-ending deaths by drug class (state), and deaths by specific drug (HHS region) | State and HHS region | Monthly | New | Checked 2026-12-02. Updated monthly. The county counts in row 10 carry no drug type, and this row supplies it at a coarser level. It may also report the share of deaths with the drug specified, which measures data quality. That detail is not checked. |
| 13 | NCHS provisional COVID-19 deaths by county | COVID-19 deaths | County | Weekly or monthly, 2020 to 2023 | New | Not checked. It marks the size of the pandemic shock in each county, for forecasting across 2020 to 2022. |

## Drug use, prescribing, and supply

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 14 | [CDC opioid dispensing rates](https://www.cdc.gov/overdose-prevention/data-research/facts-stats/opioid-dispensing-rate-maps.html) | Opioid prescriptions dispensed per 100 residents | County | Annual | October (o4) | Checked 2026-12-02. The current series runs 2019 to 2024 and covers about 98 percent of counties. An older series runs 2006 to 2019. CDC builds both from IQVIA data. |
| 15 | [CDC buprenorphine and naloxone dispensing rates](https://www.cdc.gov/overdose-prevention/data-research/facts-stats/us-dispensing-rate-maps.html) | Prescriptions dispensed per 100 residents | State confirmed. County to confirm | Annual, 2019 to 2024 | New | Checked 2026-12-02. Buprenorphine measures treatment reach. Naloxone measures overdose-reversal supply. |
| 16 | [CMS Medicare Part D opioid prescribing rates by geography](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-opioid-prescribing-rates/medicare-part-d-opioid-prescribing-rates-by-geography) | Opioid share of Part D claims | County, also state and ZIP | Annual, through 2024 | New | Checked 2026-12-02. Open CSV and API. Listed as a U.S. government work. |
| 17 | CMS Medicaid opioid prescribing rates by geography | Opioid share of Medicaid prescriptions | County, also state and ZIP | Annual, through 2024 | New | Checked 2026-12-02, through its data.gov record. |
| 18 | CMS Medicare Part D prescribers | Opioid prescribing by prescriber | Prescriber ZIP | Annual | October (r7) | Large. Row 16 gives county rates already aggregated, so this row may be unnecessary. |
| 19 | [SAMHSA NSDUH substate estimates](https://www.samhsa.gov/data/data-we-collect/nsduh-national-survey-drug-use-and-health/substate-releases) | Prevalence of use by substance, and mental health measures | Substate region. A region is a county, a group of counties, or a group of census tracts. Boundaries change between releases | Pooled three-year estimates: 2016 to 2018 and 2021 to 2023. None for 2018 to 2020 | New | Checked 2026-12-02. This is the only measure of use, as opposed to death or prescribing, below the state. |
| 20 | SAMHSA Treatment Episode Data Set, admissions | Treatment admissions by primary substance | State and metro area | Annual | New | Not checked. |
| 21 | [DEA NFLIS-Drug public data](https://www.nflis.deadiversion.usdoj.gov/publicDQSinfo.xhtml) | Substances identified in seized-drug laboratory reports | State | Annual | New | Checked 2026-12-02. The public data sets are zip files. The query system needs registration and agreement to terms. The newest public data set listed on 2026-12-02 was 2022. |
| 22 | DEA ARCOS retail drug summary reports | Opioid quantities distributed | 3-digit ZIP and state | Quarterly | New | Not checked. |
| 23 | [CBP nationwide drug seizures](https://www.cbp.gov/document/stats/nationwide-drug-seizures) | Seizure events and weight by drug type | CBP field office or sector. Not county | Monthly, from fiscal 2019 | New | Checked 2026-12-02. Open CSV. The newest file listed on 2026-12-02 covers fiscal 2021 to 2024. Attributing a CBP area to counties is a construction decision. |
| 24 | CDC AtlasPlus | HIV diagnoses (county) and hepatitis C (state) | County and state | Annual | New | Not checked. These infections track injection drug use. |

## Policy

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 25 | State drug policy dates, from PDAPS and from RAND-USC OPTIC | Effective dates of naloxone access, Good Samaritan, prescription monitoring, and cannabis laws | State | Dated events | New | Not checked. Terms unknown. |

## Treatment and health resources

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 26 | CMS NPPES provider registry | Providers by specialty | Address, to county through ZIP | Monthly file | October (r1) | The full file is large. |
| 27 | HRSA shortage area designations | Primary care and mental health shortage areas | County or sub-county | Continuous | October (r2) | |
| 28 | HRSA health center sites | Federally qualified health center locations | Address | Continuous | October (r3) | |
| 29 | CMS Provider of Services file | Hospitals and facilities | Address | Quarterly | October (r4) | |
| 30 | SAMHSA treatment facility listings | Treatment facilities and the services they offer | Address | Annual | October (r5) | |
| 31 | HRSA Area Health Resources Files | Workforce and facility supply | County | Annual | October (r6) | |

## Health status

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 32 | CDC PLACES | Model-based estimates of binge drinking, depression, smoking, and more | County | Annual release | October (s1) | |
| 33 | Census Small Area Health Insurance Estimates | Uninsured rates | County | Annual | October (s2) | |

## Economics

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 34 | BLS Local Area Unemployment Statistics | Unemployment rate and labor force | County | Monthly | October (e1) | |
| 35 | BLS Quarterly Census of Employment and Wages | Employment and wages by industry | County | Quarterly | October (e2) | |
| 36 | BEA county personal income | Income and transfer receipts by type | County | Annual | October (e3) | Suggested extension: county GDP from the same API. |
| 37 | Census Small Area Income and Poverty Estimates | Poverty and median household income | County | Annual | October (e4) | |
| 38 | Census County Business Patterns | Establishments and employment by industry | County | Annual | October (e5) | |
| 39 | Census SNAP recipient estimates | SNAP participation | County | Annual | October (e6) | The October document asks to confirm that the series still runs. |

## Housing

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 40 | HUD Fair Market Rents | Rent by bedroom count | County or metro area | Annual | October (h1) | HUD API token. |
| 41 | FHFA House Price Index | Home price index | County | Annual | October (h2) | |
| 42 | Census Building Permits Survey | New housing units permitted | County | Annual | October (h3) | |
| 43 | HUD Comprehensive Housing Affordability Strategy | Cost burden by income | County | 5-year | October (h4) | HUD API token. |
| 44 | HUD Point-in-Time counts | Sheltered and unsheltered homelessness | Continuum of Care | Annual | October (h5) | Needs row 5 to reach the county. |
| 45 | Eviction Lab | Eviction filings | County | Annual | October (h6) | Terms to check. |

## Justice

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 46 | FBI Crime Data Explorer | Drug-related arrests | Police agency | Annual, some monthly | October (j1) | API key. Needs an agency-to-county crosswalk. Reporting coverage dropped in 2021. Suggested extension: drug type and quantity from the incident-level files. |

## Social and civic

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 47 | ACS 5-year county tables | Demographics, education, housing, commuting, veterans, disability | County | Annual 5-year estimates | October (c1) | |
| 48 | CDC Social Vulnerability Index | Composite vulnerability | County | Every two years | October (c2) | |
| 49 | USDA rural-urban continuum codes | Rurality | County | 2013 and 2023 | October (c3) | |
| 50 | FCC broadband data | Broadband availability | County or finer | Semiannual | October (c4) | |
| 51 | MIT Election Lab county presidential returns | Votes by party | County | Every 4 years | October (c5) | CC0. |
| 52 | Joint Economic Committee social capital index | Social capital | County | Static | October (c6) | |
| 53 | Opportunity Insights Social Capital Atlas | Economic connectedness, cohesiveness, and civic engagement | County | Static | New | Not checked. License to check. It is newer than row 52. |

## Flows and edges

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 54 | Census county adjacency file | Shared borders | County pair | Static, per vintage | October (x1) | |
| 55 | ACS county-to-county commuting flows | Workers by home county and work county | County pair | 5-year releases | October (x2) | |
| 56 | LEHD origin-destination files | Jobs by home block and work block | Block pair, summed to county pair | Annual | October (x3) | Large. Some states have coverage gaps. |
| 57 | IRS county-to-county migration | Movers by origin and destination | County pair | Annual | October (x4) | |
| 58 | ACS county-to-county migration flows | Movers by origin and destination | County pair | 5-year releases | October (x5) | |
| 59 | FHWA National Highway System | Major road network | Line geometry, intersected with counties | Static | October (x6) | |
| 60 | [Meta Social Connectedness Index](https://data.humdata.org/dataset/social-connectedness-index) | Strength of Facebook friendship ties | County pair | Releases in 2020, 2021, and January 2026 | New | Checked 2026-12-02. Free on the Humanitarian Data Exchange. License to check. The October edges are all physical or economic. This one is a social tie. |

## Weather

| # | Source | Measures | Native geography | Native time step | Origin | Notes |
|---|---|---|---|---|---|---|
| 61 | NOAA county climate series (nClimDiv) | Temperature and precipitation | County | Monthly | New | Not checked. Few sources are county by month natively. This one is a seasonality covariate for forecasting. |

## Not on the list

Left off on 2026-12-02:

- [NEMSIS nonfatal opioid overdose dashboard](https://nemsis.org/?p=8901). The page says the dashboard is not available to the public at this time.
- [NEMSIS Public-Release Research Dataset and Data Subsets](https://nemsis.org/using-ems-data/request-research-data/research-data-resources/). Luke left these off. The form for the Data Subsets requires written approval before any other party may use the data, and it limits use to not-for-profit purposes. The research dataset carries no state identifiers.

Excluded in October, with the reason the October document gave:

- Zillow home value and rent indices. The terms restrict redistribution.
- Vera Institute incarceration trends. The license limits use to the recipient's own research.
- NEMSIS public research dataset. County, state, and ZIP fields are masked.
- ICE encounter data. It is not published at county level.
- CBP traveler and conveyance volumes. They are reported by port of entry.
- County Health Rankings. It repackages federal sources that are already on the list.

Known gaps with no open national source:

- County counts of nonfatal overdoses.
- Drug levels in wastewater.
- Drug-checking results.
