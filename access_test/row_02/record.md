# Census county population estimates

**Ready by public file download.** The July 1, 2025 estimate for the District of Columbia is 693,645 in both the [county total workbook][testmain] and the [separate age, sex, race, and Hispanic origin file][testdetail]. Both also contain an April 1, 2020 estimates base. Neither is a monthly series. The [alternate API][api] is not needed to obtain the files. Its agreement has **not** been accepted.

| Field | Finding |
|---|---|
| Row | [2 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [Census county population estimates](../../protocols/candidate_sources.md#geography). The suggested extension is tested separately below. |
| Official pages | [Population and Housing Unit Estimates Tables][tables], [county totals][totals], [county demographic characteristics][chars], [Puerto Rico municipio totals][municipios], [archived datasets][archive], [historical county tables][historic], [schedule][schedule], [methodology][methods], [errata][errata], [data tools][tools], and [Population Estimates APIs][api]. The tables below give the official file, policy, layout, and release addresses. |
| Routes | **Main:** national and state [population tables and national CSV with components][totals]; separate [municipio workbook][municipios]. **Extension:** national and state CSVs for [joint age, sex, race, and Hispanic origin][chars]. That page also offers selected-age-group and single-year-of-age files by sex. [Older releases](#release-inventory) are on the same file server. **API:** selected older vintages, e.g. [population](https://api.census.gov/data/2019/pep/population) and [age-group characteristics](https://api.census.gov/data/2019/pep/charagegroups) in the [2019 API documentation][api19]. The [tables page][tables] says current estimates are not supported by the API. The [data tools page][tools] lists QuickFacts for selected statistics; it does not identify it as an archive of both full products. No hand-only route is needed. |
| Barrier | None for the [main][testmain] or [extension][testdetail] file. The [API][api] requires a key. Access itself constitutes consent to its [terms][apiterms]. Its documented query puts the key in the URL. [Q-001](../../QUESTIONS.md#q-001-ruled) declines the agreement. No API request is authorized. |
| Terms files | See [terms evidence](#terms-evidence) for all paths, addresses, times, and hashes. The two bulk routes use the Census Bureau's open data and citation policies. Neither [product page][totals] nor the [extension page][chars] states a separate license. The API has a separate agreement. |
| Terms result | **Files: pass, attribution.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” [Public-Use Statement][cite]. **API only: other conditions; Luke declined the agreement.** “You may not modify or falsely represent content accessed through the API and still claim the source is the Census Bureau.” [Census Data API Terms of Service][apiterms]; [Q-001](../../QUESTIONS.md#q-001-ruled) also quotes the indemnity condition. |
| Automated access | The [open data policy][openfiles] points to public files. It is silent on automation of these file downloads. [Website robots][robots] says `User-agent: *` and `Disallow: /search-results.html`. [File-server robots][filesrobots] has no group for this client or wildcard prohibition. The [API terms][apiterms] allow programmatic retrieval subject to the agreement. Its [robots address][apirobots] returned HTML saying “Request Rejected”, not directives. No API query was attempted. |
| Attribution wording | “Use the suggested citation if one is provided with the publication, data, code, or tool.” [Citation guidance][cite]. For the exact suggested citation from the tested workbook, see [main product](#main-product-county-population-totals). The [extension layout][detailpdf] says “Source: U.S. Census Bureau, Population Division”. For services using the API the [terms][apiterms] give a different notice: “This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau.” |
| Test fetch | Two unauthenticated GETs to the file server returned data. See [test responses](#test-responses). The API had no usable [robots directives][apirobots]. Luke declined the [API agreement][apiterms] in [Q-001](../../QUESTIONS.md#q-001-ruled). No API request was made. |
| Native geography | Counties and county equivalents. In the [national CSV layout][totalpdf] and [joint characteristics layout][detailpdf], `STATE` and `COUNTY` are FIPS code fields. The [workbook][testmain] uses names. All years within Vintage 2025 use January 1, 2025 boundaries; the [Vintage 2020 layout][v20layout] specifies January 1, 2020. Use the geography of the release, not the year of a column. |
| Area covered | [County totals][totals] and [joint demographic files][chars]: the 50 states and District of Columbia. [Puerto Rico municipios][municipios] have totals. The [characteristics page][chars] lists Puerto Rico for the two age-and-sex products, not the race product. No American Samoa, Guam, Northern Mariana Islands, or U.S. Virgin Islands file is listed in either set of county estimates. |
| Native time step | [Main][totalpdf] and [extension][detailpdf]: annual population stocks, generally July 1. The April 1 decennial estimates base is distinct. Components in the main CSV are flows over intervals, not additional population stocks. |
| First and last period | Earliest county estimates found: [1970–1979 totals and July 1, 1970 age, sex, and race][historic]. Latest observed county estimate in the [schedule][schedule] for both products: July 1, 2025. This does not establish every intervening historical release. |
| Collection period held | Annual estimates for 2017 through 2025 are published for both products. No December or monthly county estimates on these [pages][tables]. Vintages 2016 through 2024 have county files dated during January 2017–December 2025. Vintage 2015 is the latest annual vintage found with both county products dated before January 2017. Vintage 2025 supplies the July 2025 estimates but was published in 2026. See [each release and the separate 2010–2020 intercensal series](#release-inventory). |
| Release schedule | Annual, staggered by product. Relative to July 1, the [March 2026 totals][totals] came about nine months later and the [June 2026 characteristics][chars] about twelve months later. The [schedule][schedule] assigns March and June 2027 to the corresponding July 2026 estimates. Those are scheduled dates, not observed releases. |
| Revisions | Each new vintage revises the series back to the last census. The [tables page][tables] cautions against combining vintages. The [schedule][schedule] calls the separately adjusted 2010–2020 intercensal estimates official for that decade. [Errata policy][errata]: corrections can lead to re-release of a file. No cell-level provisional/final flag is specified by either [current][totalpdf] [layout][detailpdf]. Provisional vital statistics used as inputs are not a provisional flag on each estimate. |
| History kept | Older annual vintages remain in the [file archive][archive]. The [Vintage 2020 layout][v20layout] records a July update to the May release; both file series are listed in the [2020 directory][co20]. The [Population and Housing Unit Estimates Tables page][tables] and [errata policy][errata] do not guarantee access to every pre-correction copy within a vintage. |
| Suppression | The [current main][totalpdf] and [extension][detailpdf] layouts document disclosure review. A cell suppression threshold or marker is not stated. The [Vintage 2020 main layout][v20layout] documents `X` in the 2010 Census field for areas formed after that census. It is not a suppressed annual estimate. |
| Definition breaks | See [changes by vintage](#changes-by-vintage). Boundaries, estimates bases, migration inputs, vital statistics, and the relationship to the next census all change. The [joint file layout][detailpdf] distinguishes race alone from race alone or in combination. Hispanic origin is not a mutually exclusive race. |
| Size | About **25 MiB** for one file representation of the main county totals across the releases below, including municipio totals. About **1,538 MiB** for national joint age, sex, and race files, including the six-race-group 2020 update and the intercensal file. Largest: [Vintage 2020 joint file][cc20], about **183 MiB**. See [size accounting](#size-accounting). No national data file was downloaded. |
| Rate limits | A numerical bulk download limit for this client is not stated in the [open data guidance][openfiles] or either applicable [website][robots] or [file-server][filesrobots] robots file. The API's [Right to Limit][apiterms] allows blocking for exceeding or circumventing limits; a numerical request rate is not stated in that agreement. |
| Needs from Luke | None. Use the [bulk files][totals]. Under [Q-001](../../QUESTIONS.md#q-001-ruled), ask a new question if a collection-period vintage exists only through the API. None was identified in the [release inventory](#release-inventory). Do not obtain `CENSUS_API_KEY` or accept the [API agreement][apiterms]. No one registered, signed in, supplied contact details, or accepted the agreement during the test. |
| Result | **Ready.** The [main file][testmain] and [extension file][testdetail] work under the file policies. The result does not approve API access, select a vintage, or fix the source list. |

## Main product: county population totals

The [workbook][testmain] has a District of Columbia summary and a named county-equivalent line. Both show 689,544 at the estimates base and 693,645 on July 1, 2025. These lines describe different summary levels; do not interpret their sum as a population. The [national CSV][totalcsv] also has component measures and identifiers. The access test did not filter that file or obtain it.

The [workbook][testmain] gives this suggested citation:

> Annual Estimates of the Resident Population for Counties in District of Columbia: April 1, 2020 to July 1, 2025 (CO-EST2025-POP-11)
>
> Source: U.S. Census Bureau, Population Division
>
> Release Date: March 2026

## Suggested extension: county age, sex, and race detail

The [District of Columbia CSV][testdetail] has 80 columns and 133 records for state `11`, county `001`, summary level `050`. There are 19 age-group codes for each of seven date codes. The [layout][detailpdf] defines age group `0` as all ages, codes `1` through `18` as age groups, and `YEAR=1` as the estimates base, not the first July estimate. Each `TOT_POP` for all ages matches the corresponding workbook cell. Puerto Rico is not one of the 51 state-level files for this joint distribution. The [age-and-sex products][chars] include it, but have no race detail.

## Test responses

`python3 access_test/row_01/probe.py ADDRESS --row 2 --save NAME` makes one request. Use the file addresses below, check the current policies first, and use a new file name for a later access test. The program accepts no credentials or API queries. The adjacent JSON files describe the responses. No API terms were accepted.

| Product | Original bytes | GET address | UTC | HTTP | Bytes | Format | SHA-256 |
|---|---|---|---|---:|---:|---|---|
| Main | [co-est2025-pop-11.xlsx](evidence/co-est2025-pop-11.xlsx) | <https://www2.census.gov/programs-surveys/popest/tables/2020-2025/counties/totals/co-est2025-pop-11.xlsx> | 2026-12-02T21:53:35+00:00 | 200 | 12,916 | Excel workbook | `9fe3ff14ed6eff041f696aee72efc7745c392e15227eb8f87ba5d3be9756c268` |
| Suggested extension | [cc-est2025-alldata-11.csv](evidence/cc-est2025-alldata-11.csv) | <https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/asrh/cc-est2025-alldata-11.csv> | 2026-12-02T21:53:36+00:00 | 200 | 49,773 | CSV | `8716a3244d9e62728e18e05786ded39b853685265c54ef2d9e1dbaeac9760d30` |

## Terms evidence

The public-file policies and two robots files were saved earlier in this same run for the same two hosts. The links reuse the exact bytes. The API terms and API robots reply were saved separately. The last is a rejection page, not a robots policy. No API data were retrieved.

| Saved file | Address | UTC | SHA-256 |
|---|---|---|---|
| [citation.html](../row_01/evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T21:43:19+00:00 | `57fc505296550fa204f2aef22e9c1fc0e54553f9b8e3e6fb2f3d7223c8199137` |
| [open-data.html](../row_01/evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T21:46:43+00:00 | `93d00da45a86668b8aa8a101f3c934e2bc90a4c89826eb858f59429da626812a` |
| [open-gov.html](../row_01/evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T21:43:20+00:00 | `d852565863684ce5a7f9f9d97d620cd40499889b16cd4e9e49f5d307173c0f71` |
| [policies.html](../row_01/evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T21:46:40+00:00 | `64a9b8fa19800f7f0083c7fbf9f53338f5b210cca76c1ee12b676f72dbaeae84` |
| [privacy-policy.html](../row_01/evidence/privacy-policy.html) | <https://www.census.gov/about/policies/privacy/privacy-policy.html> | 2026-12-02T21:46:41+00:00 | `165c8c14378c92c8fa6f9d7068ff29e068b8e5ef9b0e492d457c5a09489bd4d3` |
| [privacy.html](../row_01/evidence/privacy.html) | <https://www.census.gov/about/policies/privacy.html> | 2026-12-02T21:43:18+00:00 | `382632d574bf7403d175ee6946c26244ff468753e1846e7ba01069f8a4e32668` |
| [census-robots.txt](../row_01/evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [files-robots.txt](../row_01/evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [api-terms.html](evidence/api-terms.html) | <https://www.census.gov/data/developers/about/terms-of-service.html> | 2026-12-02T21:53:35+00:00 | `7c64ac73ad63906ef277ce604822596794200f5dbc97dfb9bbb93228fb10459e` |
| [api-robots.txt](evidence/api-robots.txt) | <https://api.census.gov/robots.txt> | 2026-12-02T21:53:35+00:00 | `aecf77c56fed985bf4c646d6ce04977e7390a61e1a0b2d2cd4051449b1dc9d6c` |

## Release inventory

These dates and rounded sizes are from the public file indexes. A file modification date is evidence that an edition exists, not necessarily its initial release date. The national file under `counties/totals` includes state as well as county records. The last column identifies the separate Puerto Rico municipio series.

| Vintage | County totals: national CSV date and size | Joint characteristics: national CSV date and size | Municipio total file index |
|---|---|---|---|
| 2015 | [2016-09-01, 2.1M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2015/counties/totals/) | [2016-09-01, 112M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2015/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2010-2015/municipios/totals/) |
| 2016 | [2017-03-23, 2.4M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2016/counties/totals/) | [2017-06-22, 126M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2016/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2010-2016/municipios/totals/) |
| 2017 | [2018-03-22, 2.8M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2017/counties/totals/) | [2018-06-21, 140M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2017/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2010-2017/municipios/totals/) |
| 2018 | [2019-04-18, 3.1M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2018/counties/totals/) | [2019-06-20, 154M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2018/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2010-2018/municipios/totals/) |
| 2019 | [2020-03-26, 3.5M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/counties/totals/) | [2020-06-25, 168M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2019/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2010-2019/municipios/totals/) |
| 2020 | [2021-05-04, 3.8M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/totals/) | [2021-07-12, 183M](https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/municipios/totals/) |
| 2021 | [2022-03-24, 631K](https://www2.census.gov/programs-surveys/popest/datasets/2020-2021/counties/totals/) | [2022-06-30, 42M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2021/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2020-2021/municipios/totals/) |
| 2022 | [2023-03-30, 1.0M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2022/counties/totals/) | [2023-06-22, 57M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2022/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2020-2022/municipios/totals/) |
| 2023 | [2024-03-14, 1.3M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2023/counties/totals/) | [2024-06-27, 71M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2023/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2020-2023/municipios/totals/) |
| 2024 | [2025-03-13, 1.7M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/) | [2025-06-26, 85M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2020-2024/municipios/totals/) |
| 2025 | [2026-03-26, 2.0M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/) | [2026-06-25, 100M](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/asrh/) | [Puerto Rico municipios](https://www2.census.gov/programs-surveys/popest/tables/2020-2025/municipios/totals/) |

In addition to the annual vintages:

- **July 2021 updates to Vintage 2020.** The [main layout][v20layout] and [joint six-group layout][v20detail] document the addition of an April 1, 2020 estimate to products originally released in May and June 2021. This is an estimate rolled forward from the **2010** Census. It is not the new 2020-based series. Both the [county totals directory][co20] and the [joint characteristics directory][cc20] retain files.
- **2010–2020 intercensal release.** The [county table directory][ictot] lists the national workbook on November 7, 2024. The [municipio directory][icpr] also has a workbook. The [county characteristics directory][icchar] lists joint age, sex, race, and Hispanic origin files dated September 30, 2025. These estimates reconcile the 2010-based series to the 2020 Census. The [schedule][schedule] distinguishes them from both the earlier postcensal series and the current 2020-based series. Do not collapse the three by year.

## Size accounting

This is a transfer estimate, not a decision about which products to collect. It counts whole files, not just in-period columns. It does not count state copies twice. Sizes marked K and M in the [public archive][archive] are rounded.

- **Main:** The eleven national CSVs in the [release inventory](#release-inventory) total about 24.3 MiB. Add 387 KiB for the [July 2021 update][co20], 297 KiB for the [intercensal workbook][ictot], and roughly 0.15 MiB for the linked municipio releases including the [intercensal municipio workbook][icpr]. The result is about 25 MiB. The largest single main CSV is Vintage 2020, about 3.8 MiB. Workbook copies of the same annual county series are not added to this estimate.
- **Suggested joint detail:** The corresponding eleven national joint CSVs total about 1,238 MiB. Add 131 MiB for the [July 2021 six-race-group update][cc20] and 169 MiB for the [intercensal joint file][icchar]. That gives about 1,538 MiB, or 1.50 GiB. Several national releases exceed the single-file GitHub limit. Preserve the whole-file and part hashes if splitting one in collection. Do not truncate a vintage.
- **Other published detail:** Age and sex without race are also available. For example, the [Vintage 2025 directory][cc25] lists a 9.7 MiB selected-age-group national file and a 100 MiB single-year-of-age national file in addition to the 100 MiB joint file. The joint-file estimate does not count these distinct products or imply that an age-and-sex-only file supplies Puerto Rico race counts.

## Changes by vintage

These changes affect comparisons across releases. Each link identifies the publisher's release notes. The estimate year alone does not identify the method. The [Vintage 2020 layout][v20layout] also describes the 2019 split of Valdez-Cordova Census Area in Alaska and the resulting `X` markers in the 2010 Census field.

| Release | Changes affecting the county estimates |
|---|---|
| [Vintage 2016][rn16] | The emigration groups and rates changed. The source approximated a three-year survey input after that survey product ended. It changed the handling of duplicate child tax records and the assignment of race and Hispanic origin to unmatched tax records. |
| [Vintage 2017][rn17] | The source revised emigration residuals, life tables, native-born migration inputs, and pooled survey files. It used Medicare addresses for migration at ages 65 and older and limited the influence of clustered tax-filing addresses. |
| [Vintage 2018][rn18] | The source changed the immigration question used for state totals and the life tables used for emigration. It used air traffic data for Hurricane Maria migration and held prior Medicare migration rates constant. The birth input lag increased to three years after a change to race imputation in vital statistics. |
| [Vintage 2019][rn19] | Air travel data captured post-hurricane return migration to Puerto Rico. Earlier Medicare rates continued for a second year. The birth input lag increased to four years. |
| [Vintage 2020][rn20] | Pandemic-era international migration estimates used air travel, visa, and Canadian data. Foreign inputs for native-born migration changed. Medicare updates revised earlier county migration estimates. The source used local rather than national race and Hispanic origin assignments for newborns and adjusted deaths using provisional mortality data. |
| [Vintage 2021][rn21] | A blended 2020 base combined census totals, Demographic Analysis, and Vintage 2020 demographic detail. Adjusted vital statistics and administrative migration inputs addressed the pandemic. Group quarters population was held constant from the base to July 2021. Puerto Rico moved to flight-based net migration; the time alignment for five-year survey inputs changed. |
| [Vintage 2022][rn22] | The blended base used revised geography and disclosure-protected population counts. Connecticut switched from eight counties to nine planning regions. The source stopped bridging birth and death records from the older race categories. Provisional vital statistics and migration recovery adjustments changed. Migration components were redefined by birthplace, emigration rates and survey pools changed, and municipio migration rates used a new decade of inputs. |
| [Vintage 2023][rn23] | Hispanic origin for the total resident base came from the 2020 Census redistricting file instead of Vintage 2020 estimates. The Puerto Rico blended base method did not change. |
| [Vintage 2024][rn24] | Puerto Rico group quarters inputs changed. A transition to a single vital statistics source began. The source raised its national estimate of humanitarian immigration for 2021–2024 and distributed that adjustment to states and counties. |
| [Vintage 2025][rn25] | The base uses the 2020 Modified Age and Race Census file, with an adjustment using Vintage 2020 county age-by-sex totals at ages 0–10. Puerto Rico has no such adjustment. National Center for Health Statistics data became the sole vital statistics source. Birth distributions reflect the new base. Prior Medicare rates and shorter tax-return inputs were used for domestic migration. Immigration court records changed the county distribution of humanitarian migrants; Mexican survey data changed emigration estimates. |
| [2010–2020 intercensal][schedule] | The time series was adjusted to reconcile the two decennial endpoints. It is a different estimate for the same historical period, not a new county observation date. |

The [methodology index][methods] links to the current methods and intercensal methods. The release notes and file layouts below are saved as served. Each adjacent JSON file records address, time, size, and SHA-256.

| Documentation | Original address |
|---|---|
| [2016-est-relnotes.pdf](evidence/2016-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2016/2016-est-relnotes.pdf> |
| [2017-est-relnotes.pdf](evidence/2017-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2017/2017-est-relnotes.pdf> |
| [2018-est-relnotes.pdf](evidence/2018-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2018/2018-est-relnotes.pdf> |
| [2019-est-relnotes.pdf](evidence/2019-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2019/2019-est-relnotes.pdf> |
| [2021-est-relnotes.pdf](evidence/2021-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2021/2021-est-relnotes.pdf> |
| [2022-est-relnotes.pdf](evidence/2022-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2022/2022-est-relnotes.pdf> |
| [2023-est-relnotes.pdf](evidence/2023-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2023/2023-est-relnotes.pdf> |
| [2024-est-relnotes.pdf](evidence/2024-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2024/2024-est-relnotes.pdf> |
| [2025-est-relnotes.pdf](evidence/2025-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2025/2025-est-relnotes.pdf> |
| [CC-EST2025-ALLDATA.pdf](evidence/CC-EST2025-ALLDATA.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2020-2025/CC-EST2025-ALLDATA.pdf> |
| [CO-EST2025-ALLDATA.pdf](evidence/CO-EST2025-ALLDATA.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2020-2025/CO-EST2025-ALLDATA.pdf> |
| [cc-est2020-alldata6.pdf](evidence/cc-est2020-alldata6.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2010-2020/cc-est2020-alldata6.pdf> |
| [co-est2020.pdf](evidence/co-est2020.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2010-2020/co-est2020.pdf> |
| [v2020-est-relnotes.pdf](evidence/v2020-est-relnotes.pdf) | <https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2020/v2020-est-relnotes.pdf> |

[tables]: https://www.census.gov/programs-surveys/popest/data/tables.html
[totals]: https://www.census.gov/data/tables/time-series/demo/popest/2020s-counties-total.html
[chars]: https://www.census.gov/data/tables/time-series/demo/popest/2020s-counties-detail.html
[municipios]: https://www.census.gov/data/tables/time-series/demo/popest/2020s-total-puerto-rico-municipios.html
[archive]: https://www2.census.gov/programs-surveys/popest/datasets/
[historic]: https://www.census.gov/data/tables/time-series/demo/popest/pre-1980-county.html
[schedule]: https://www.census.gov/programs-surveys/popest/about/schedule.html
[methods]: https://www.census.gov/programs-surveys/popest/technical-documentation/methodology.html
[errata]: https://www.census.gov/programs-surveys/popest/data/errata-notes.html
[tools]: https://www.census.gov/programs-surveys/popest/data/data-tools.html
[api]: https://www.census.gov/data/developers/data-sets/popest-popproj/popest.html
[api19]: https://www.census.gov/data/developers/data-sets/popest-popproj/popest.Vintage_2019.html
[co20]: https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/totals/
[cc20]: https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/counties/asrh/
[ictot]: https://www2.census.gov/programs-surveys/popest/tables/2010-2020/intercensal/county/
[icpr]: https://www2.census.gov/programs-surveys/popest/tables/2010-2020/intercensal/municipios/
[icchar]: https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/county/asrh/
[cc25]: https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/asrh/
[apiterms]: https://www.census.gov/data/developers/about/terms-of-service.html
[apirobots]: https://api.census.gov/robots.txt
[testmain]: https://www2.census.gov/programs-surveys/popest/tables/2020-2025/counties/totals/co-est2025-pop-11.xlsx
[testdetail]: https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/asrh/cc-est2025-alldata-11.csv
[detailpdf]: https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2020-2025/CC-EST2025-ALLDATA.pdf
[totalpdf]: https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2020-2025/CO-EST2025-ALLDATA.pdf
[v20layout]: https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2010-2020/co-est2020.pdf
[v20detail]: https://www2.census.gov/programs-surveys/popest/technical-documentation/file-layouts/2010-2020/cc-est2020-alldata6.pdf
[open]: https://www.census.gov/about/policies/open-gov.html
[cite]: https://www.census.gov/about/policies/citation.html
[openfiles]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[robots]: https://www.census.gov/robots.txt
[filesrobots]: https://www2.census.gov/robots.txt
[rn16]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2016/2016-est-relnotes.pdf
[rn17]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2017/2017-est-relnotes.pdf
[rn18]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2018/2018-est-relnotes.pdf
[rn19]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2019/2019-est-relnotes.pdf
[rn20]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2010-2020/v2020-est-relnotes.pdf
[rn21]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2021/2021-est-relnotes.pdf
[rn22]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2022/2022-est-relnotes.pdf
[rn23]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2023/2023-est-relnotes.pdf
[rn24]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2024/2024-est-relnotes.pdf
[rn25]: https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2025/2025-est-relnotes.pdf
[totalcsv]: https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv
