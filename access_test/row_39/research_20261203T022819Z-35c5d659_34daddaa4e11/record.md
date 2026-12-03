# Row 39 — Census SNAP recipient estimates

| Field | Finding |
|---|---|
| Row | 39 in [the candidate list](../../../protocols/candidate_sources.md). |
| Source | Census SNAP recipient estimates. The official [SAIPE Model Input Data][tables] page labels the series “County SNAP Benefits Data.” The [county guidance][guidance] describes administrative counts of **people**, generally from the USDA Food and Nutrition Service or directly from state offices. Census controls county values to its state-level 12-month-average variable. These are inputs to the SAIPE poverty model, not modeled poverty outcomes, direct ACS household counts, or unadjusted administrative caseloads. |
| Official pages | [SAIPE Model Input Data][tables], [data-input overview][inputs], [county SNAP guidance][guidance], [model layout index][layouts], [county data dictionary][layout], [file directory][archive], [parent directory][parent], [treemap entry][treemap], [live treemap][app], [app code][js], and [SAIPE methodology][method] and annual change pages. [Evidence](evidence/) holds exact addresses, request times, statuses and hashes. |
| Routes | **Official files:** the [file directory][archive] offers the [county CSV][csv] and [county XLS][xls] at stable time-series paths. The publishing page lists XLS and points to the directory for other formats. **Interactive:** the [treemap entry][treemap] redirects to the [live treemap][app]. [App code][js] loads separate files named `snap.<year>.json`. The tool shows participant counts, population and rates; equivalence to the time-series file is not verified. [Census SAIPE API documentation][api] describes poverty and income estimates rather than a county SNAP input endpoint. No separate SNAP API or manual-only route was identified. |
| Barrier | **Files:** none. The [CSV][csv] returned data without a key, sign-in, payment, consent or manual steps. **Treemap:** no account or assent on the [app page][app]. The dated JSON files tested by header did not require credentials. No separate API terms were accepted. |
| Terms files | Reused Census-wide open-data, citation, and robots evidence. [Policy and robots evidence](#policy-and-robots-evidence) records the saved path, address, time, hash and scope. The [product page][tables], [county layout][layout] and [treemap][app] state no separate license or redistribution restriction. |
| Terms result | **Passes; attribution.** The [Census Open Government page][open] says, “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” The [citation guidance][cite] requires use of the suggested citation when one is provided. No agreement accepted. |
| Automated access | The [open-data policy][policy] does not state a restriction on automating the public file and app requests. The [web robots file][webrobots] has `User-agent: *` and `Disallow: /search-results.html`. No request used that path. The [file-host robots file][filerobots] lists named agents, none matching SubstanceNet, and has no wildcard group. |
| Attribution wording | [Census guidance][cite]: “Use the suggested citation if one is provided with the publication, data, code, or tool.” The [CSV][csv] states, “Source: U.S. Census Bureau, Small Area Income and Poverty Estimates (SAIPE) Program, January 2026, Project No. P-7502872 / Approval CBDRB-FY25-0429.” Preserve this citation and the separate release-date line as published. |
| Test fetch | The [county CSV GET][csv] returned HTTP 200, `text/csv`, 786,292 bytes, on 2026-12-03 at 03:39:12 UTC. The [original file](evidence/cntysnap.csv) has SHA-256 `0382741f56d958553dfb2733b741b0b0eb8d1a2c1ab97f615701422b6aae819e`. See [request record](evidence/cntysnap.csv.json). This was the only numerical body requested. The [workbook HEAD](evidence/cntysnap-xls-head.json) and four [treemap headers](#release-and-file-inventory) also returned HTTP 200. |
| Native geography | County or county equivalent and separate state-level totals. The [layout][layout] names state FIPS and county FIPS. The [CSV][csv] publishes the code fields without leading zero padding and uses county code `0` for state-level rows. The table has a historical roster with different active codes across observation years. The exact boundary vintage used for each SNAP year is not stated. See [geography evidence](#test-and-checks). |
| Area covered | The [layout][layout] specifies all states and the District of Columbia. The [CSV][csv] contains 51 jurisdiction totals and 3,163 distinct non-state identifier pairs across the entire historical roster. It includes a separate county-equivalent District of Columbia row. No Puerto Rico, U.S. Virgin Islands, American Samoa, Guam or Northern Mariana Islands are in the file. |
| Native time step | Annual reference date labeled July, not an October measure. The [guidance][guidance] says most states use July recipient counts but some provide nearby periods. The state values used to control county counts are 12-month averages. The [CSV][csv] has one column per available July. |
| First and last period | July 1989, July 1993, July 1995, and each July from 1997 through 2023: 30 observation columns in the [layout][layout] and [CSV][csv]. Latest verified observation: July 2023. Neither the [treemap selector][app] nor the [model input directory][archive] verifies July 2024 or 2025. |
| Collection period held | The [CSV][csv] holds seven observation years: July 2017, 2018, 2019, 2020, 2021, 2022 and 2023; no July 2024 or 2025. The [current listing][tables] and file server were updated in January 2026. This confirms the series was still published then, not that another observation year is available. No series-specific inventory of publication dates during 2017–2025 or the latest **release** dated before January 2017 could be established. The dated treemap filenames label observation years, not original publication dates. See [release and file inventory](#release-and-file-inventory). |
| Release schedule | Annual reference periods; a fixed publishing interval and lag are not stated in [county guidance][guidance] or the [product listing][tables]. January 2026 is about 30 months after July 2023 but is the current listing and citation date, not a verified first-release date for July 2023. The distinct December 2022 line embedded in the [CSV][csv] cannot date the current contents. |
| Revisions | The [current directory][archive] has one pair of stable county filenames, not a revision ledger. The [layout][layout] and [CSV][csv] have no provisional/final indicator. Whether values change in earlier columns, and whether superseded versions are preserved, is not stated. |
| History kept | The [current directory][archive] exposes accumulated history in the live CSV and workbook. It does not list immutable annual editions of that source table. The [treemap][app] lists year-specific files for 2000–2023 but does not list historical versions of the same year. No retention guarantee is stated. |
| Suppression | The [guidance][guidance] and [layout][layout] state no SNAP-specific threshold or marker rule. In the [CSV][csv], 662 empty observation cells and 35 literal space-padded dash strings (` -   `) are distinct from the one explicit zero. The dashes occur only in the pre-2017 columns. For July 2017–2023, 20–22 county rows per column are blank. Some blanks coincide with geography changes, and Kalawao is blank throughout the file. Do not ascribe an undocumented meaning to any blank or dash. |
| Definition breaks | The [tested file][csv] switches Connecticut from eight county rows through July 2020 to nine planning-region rows from July 2021. In Alaska, Valdez-Cordova has values through July 2018 and Chugach and Copper River have values starting July 2019. The [2022 SAIPE poverty-model changes][change22] date the Connecticut change to the 2022 model, and the [2020 model changes][change20] describe an Alaska change in the 2020 model. Those model-year labels do not override the observed input columns. The [county guidance][guidance] records differences in reporting period and state controls, not when they changed. No additional SNAP-specific in-period method break was identified in the [annual SAIPE change pages][method]. |
| Size | The [CSV][csv] is 786,292 bytes including all 30 observation periods. The alternate [workbook][xls] advertises 900,096 bytes, the larger of those two official county model-input files. They total 1,686,388 bytes if both formats are retained; this is not a format selection. Four sampled [treemap JSON headers](#release-and-file-inventory) range from 700,176 to 1,000,358 bytes. The full alternate-route size and the largest file across unverified historical editions are not stated. |
| Rate limits | No numerical limit for these routes is stated in the [open-data policy][policy], [website robots file][webrobots] or [file-server robots file][filerobots]. |
| Needs from Luke | None for the [official file route][archive]. No other route was shown to hold additional SNAP observation years. |
| Result | **Ready by official Census file.** The [county CSV][csv] returned the named administrative input series. The latest verified July is 2023, even though the [publication page][tables] is dated January 2026. The conflicting date, unavailable release history and unverified later observations remain open technical questions, not requirements for credentials or owner authorization. |

## Policy and robots evidence

Row 37 used the same [SAIPE catalog][catalog], `www.census.gov` publication site and `www2.census.gov` archive. Its [terms review](../../row_37/research_20261203T022819Z-35c5d659_232b291b8bc1/record.md#policy-and-robots-evidence) applies to these Census-publication files. The treemap and all requested assets use the same `www.census.gov` host. No separate API, third-party provider site, or usage policy was assumed to be covered.

| Saved copy | Address | UTC | SHA-256 |
|---|---|---|---|
| [Policies](../../row_01/evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T21:46:40+00:00 | `64a9b8fa19800f7f0083c7fbf9f53338f5b210cca76c1ee12b676f72dbaeae84` |
| [Open Government](../../row_01/evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T21:43:20+00:00 | `d852565863684ce5a7f9f9d97d620cd40499889b16cd4e9e49f5d307173c0f71` |
| [Open data](../../row_01/evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T21:46:43+00:00 | `93d00da45a86668b8aa8a101f3c934e2bc90a4c89826eb858f59429da626812a` |
| [Citation](../../row_01/evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T21:43:19+00:00 | `57fc505296550fa204f2aef22e9c1fc0e54553f9b8e3e6fb2f3d7223c8199137` |
| [Website robots](../../row_01/evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [File-server robots](../../row_01/evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |

## Release and file inventory

The [product page][tables] is dated January 27, 2026. The CSV citation says January 2026, and the [directory][archive] and [CSV response](evidence/cntysnap.csv.json) identify January 27, 2026 as the file modification date. The embedded three-line table description still says “Release Date:  December 2022” even though there is a July 2023 column. No original publication date can be inferred from those conflicting source strings. The [parent directory][parent] and named [archive][archive] give no other county SNAP versions. Row 37's publication dates describe modeled poverty estimates, not the SNAP file.

| Observation label | Saved release evidence |
|---|---|
| July 2016 and earlier | The [county CSV][csv] contains historical July columns back to 1989, including 2015 and 2016. No preceding release date is verified. The [2016 treemap file header](evidence/treemap-2016-head.json) advertises 1,000,358 bytes. |
| July 2017 | The [county CSV][csv] has `Jul-2017`. The [2017 treemap file header](evidence/treemap-2017-head.json) advertises 1,000,245 bytes. |
| July 2018, 2019, 2020 and 2021 | The [county CSV][csv] has distinct July columns; the [treemap][app] has corresponding selector entries. No individual body or header was requested. |
| July 2022 | The [county CSV][csv] has `Jul-2022`. The [2022 treemap file header](evidence/treemap-2022-head.json) advertises 700,203 bytes. |
| July 2023 | The [county CSV][csv] has `Jul-2023`. The [2023 treemap file header](evidence/treemap-2023-head.json) advertises 700,176 bytes. |
| July 2024 and 2025 | No corresponding column in the [layout][layout] or [tested CSV][csv], no other county time-series filename in the [archive][archive] and no selector in the [treemap][app]. Continued publication beyond the July 2023 observation year is unverified. |

The four treemap HEADs returned `application/json` on December 3, 2026. They carry June 24, 2026 Last-Modified headers, not original publication dates. No JSON bodies were requested. Next technical work, if selected: seek an official dated edition inventory, clarify whether the latest column is current, and verify the marker definitions and county boundary vintages. Do not substitute ACS counts, USDA national or state totals, or observations from the poverty model.

## Test and checks

- The [original CSV](evidence/cntysnap.csv) has three preamble records, one field-name record and 3,214 data records. Each record has 33 fields. The 51 state totals use county code `0`. The 3,163 non-state rows include inactive historical identifiers. Each state-and-county pair is unique. Autauga County appears as state `1`, county `1`, with July 2023 value `7,616`. Keep the CSV and its published string representations unchanged.
- The [CSV][csv] has 3,141 numeric county cells each in July 2017 and 2018; 3,142 each in July 2019 and 2020; and 3,143 each in July 2021, 2022 and 2023. The July 2019 numeric count includes the published `0` for King County, Texas. This is not a blank or a dash. The Hawaii Kalawao County row contains blanks in all 30 columns.
- The [request program](probe.py) sent the prescribed User-Agent on all 24 requests. It saved 19 bodies, 17 HTTP 200 and two HTTP 301, and five successful HEAD records. The methodology index lead returned 301 to the already saved [methodology page][method]. The old [treemap entry][treemap] returned 301; its official target returned 200. No request returned a 4xx or 5xx. No bulk collection, API agreement, key or sign-in was used.
- The first offline data check rejected ungrouped four-digit counts. North Slope Borough, Alaska, contains both `1076` and `1,082` in different columns. The validator now accepts both published representations. The source bytes did not change. The rerun passed.
- See [validation output](validation.txt) for field, citation/provenance, sample data, size and credential checks. The worker did not edit the global summary or status. The coordinator must check global uniqueness, inventory and any open-question links before integration.

[tables]: https://www.census.gov/data/datasets/time-series/demo/saipe/model-tables.html
[inputs]: https://www.census.gov/programs-surveys/saipe/guidance/model-input-data.html
[guidance]: https://www.census.gov/programs-surveys/saipe/guidance/model-input-data/snap.html
[layouts]: https://www.census.gov/programs-surveys/saipe/technical-documentation/file-layouts/model-layouts.html
[layout]: https://www2.census.gov/programs-surveys/saipe/technical-documentation/file-layouts/prod-estimate/cntysnaplayout.txt
[archive]: https://www2.census.gov/programs-surveys/saipe/datasets/time-series/model-tables/
[parent]: https://www2.census.gov/programs-surveys/saipe/datasets/time-series/
[csv]: https://www2.census.gov/programs-surveys/saipe/datasets/time-series/model-tables/cntysnap.csv
[xls]: https://www2.census.gov/programs-surveys/saipe/datasets/time-series/model-tables/cntysnap.xls
[treemap]: https://www.census.gov/data/data-tools/saipe-snap-treemap.html
[app]: https://www.census.gov/data-tools/demo/saipe_treemap/saipe_snap_treemap.html
[js]: https://www.census.gov/data-tools/demo/saipe_treemap/snap_treemap.js
[method]: https://www.census.gov/programs-surveys/saipe/technical-documentation/methodology.html
[change20]: https://www.census.gov/programs-surveys/saipe/technical-documentation/methodology/estimation-changes/2020-change.html
[change22]: https://www.census.gov/programs-surveys/saipe/technical-documentation/methodology/estimation-changes/2022-change.html
[api]: https://www.census.gov/programs-surveys/saipe/data/api.html
[catalog]: https://www.census.gov/programs-surveys/saipe/data/datasets.html
[open]: https://www.census.gov/about/policies/open-gov.html
[policy]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[cite]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
