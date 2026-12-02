# OMB metropolitan and micropolitan delineation files

**Ready.** The Census Bureau publishes the county memberships in Excel. The Office of Management and Budget publishes the underlying delineations in bulletin appendices. The [historical workbooks][history] include August 2017 and two distinct releases in 2018. The [current workbook][workbook] is dated July 2023. There is no 2025 workbook on the [release page][current]. These are dated definitions, not annual measurements.

| Field | Finding |
|---|---|
| Row | [3 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [OMB metropolitan and micropolitan delineation files](../../protocols/candidate_sources.md#geography). |
| Official pages | [Census Bureau geography index][geographies], [reference files][reference], [current files][current], [historical files][history], [delineation guidance][method], [area definitions][definitions], [standards][standards], and [bulletins][bulletins]. The [release inventory](#release-inventory) links to both publishers' files. |
| Routes | **Bulk file (Excel):** use List 1, “Core based statistical areas (CBSAs), metropolitan divisions, and combined statistical areas (CSAs)” on the [current][current] and [historical][history] pages. List 2 is principal cities, not county membership. **Bulk file (PDF):** the [Census Bureau bulletin index][bulletins] links to original OMB releases. In [OMB Bulletin No. 17-01][pdf17], List 2 gives metropolitan county components and List 4 gives micropolitan county components. Bulletin list numbers do not match workbook numbers. Page 45 of the bulletin names the component counties and uses italics for central counties; the workbook supplies explicit codes and roles. Neither publisher lists an API, query form, or manual-only route for the delineation files themselves. |
| Barrier | None for the [workbook][workbook] or the [bulletin][pdf17]. Both are direct downloads. Neither test sent credentials, submitted a form, or accepted an agreement. |
| Terms files | [Policy and robots evidence](#policy-and-robots-evidence) gives each saved file, address, time, and hash. The [Census Bureau product pages][current] and [historical file index][history] do not state a separate workbook license. The [White House copyright policy][copyright] covers the government-produced OMB publication. |
| Terms result | **Workbook: pass, attribution.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” [Public-Use Statement][citation]. **OMB bulletin: pass, public domain.** “Pursuant to federal law, government-produced materials appearing on this site are not copyright protected.” [White House copyright policy][copyright]. The policy distinguishes third-party material. The [bulletin][pdf17] is issued by OMB. Its guidance on statistical uses is not a redistribution agreement. |
| Automated access | The [Census Bureau file guidance][openfiles] and [White House copyright][copyright] and [privacy][whprivacy] policies are silent on automated file downloads. The [Census Bureau website robots file][webrobots] gives `User-agent: *` and `Disallow: /search-results.html`. The [file-server robots file][filerobots] names other agents. The [White House robots file][whrobots] gives `User-agent: *`, `Disallow: /*?s=`, `Disallow: /*&s=`, and `Disallow:`. None bars the file paths in the inventory. |
| Attribution wording | “Use the suggested citation if one is provided with the publication, data, code, or tool.” [Census Bureau citation guidance][citation]. The [July 2023 workbook][workbook] says: `Source: File prepared by U.S. Census Bureau, Population Division, based on OMB, July 2023 delineations <https://www.whitehouse.gov/wp-content/uploads/2023/07/OMB-Bulletin-23-01.pdf>.` A fixed notice for the [OMB bulletin][pdf17]: not stated in the [government-materials policy][copyright]. |
| Test fetch | Two unauthenticated GET requests returned HTTP 200. See [test responses](#test-responses) for the exact requests, times, sizes, paths, formats, and hashes. |
| Native geography | One component county or county equivalent per row of the [July 2023 workbook][workbook]. `FIPS State Code` is two characters; `FIPS County Code` is three. `CBSA Code` identifies the area. The county role is `Central` or `Outlying`. Metropolitan division and combined statistical area are separate, optional memberships. July 2023 uses the nine Connecticut planning regions. The calendar reference date for all county boundaries in each edition is not stated on the [file index][history]. Do not infer it from the year of the OMB standards. |
| Area covered | The [July 2023 file][workbook] has 1,915 distinct component counties or equivalents across the 50 states, District of Columbia, and Puerto Rico. Of these, 71 are municipios. No other territory appears. There are 387 metropolitan and 538 micropolitan areas outside Puerto Rico and six metropolitan and four micropolitan areas in Puerto Rico. This is not a list of every county. For example, [OMB Bulletin No. 17-01, p. 7][pdf17] explicitly counts 1,317 U.S. counties outside its 2017 classification. |
| Native time step | A [delineation][method] is the list of components at a particular point in time. Each edition has a release date, not one observation per county per month. |
| First and last period | Standard metropolitan delineations were first issued in 1949, according to the [Census Bureau history][definitions]. The [historical files][history] start in October 1950. Metro **and micro** under the core based statistical area system first appeared in [June 2003][review]. The latest posted delineation is [July 2023][current]. |
| Collection period held | Five editions dated January 2017 through December 2025: August 2017, April 2018, September 2018, March 2020, and July 2023. July 2015 is the latest preceding edition. See [release inventory](#release-inventory). The candidate list's three years are incomplete. There is no distinct delineation for each intervening year or for 2024 or 2025 on the [bulletin list][bulletins]. |
| Release schedule | The [delineation guidance][method] describes a standards review each decade, new delineations after the census, and updates between censuses using population estimates and updated commuting data. The [2017 bulletin][pdf17] says its delineations take effect immediately. [July 2023][definitions] used the 2020 Census, 2016–2020 American Community Survey, and Vintage 2021 population estimates. A fixed publication day or uniform lag from the end of a measurement period: not stated. |
| Revisions | A new delineation supersedes the preceding one. The [2017 bulletin][pdf17] supersedes July 2015. The [July 2023 release supersedes March 2020][changes23]. Areas can be recognized, merged, reassigned, or dropped as the inputs change. The [Census Bureau][definitions] cautions against unqualified comparisons across releases. A rule for revising a workbook in place or a provisional/final marker for individual rows: not stated on the [file pages][current]. |
| History kept | The [historical file page][history] retains selected editions back to 1950, including both 2018 editions. The [Census Bureau bulletin index][bulletins] links directly to the earlier PDF files even though the [current White House bulletin index][whindex] lists recent fiscal bulletins. Retention of every correction within an edition: not stated. |
| Suppression | No statistical suppression rule or marker is stated on the [file page][current] or in the [test workbook][workbook]. An unclassified county is outside the published membership list. A blank division or combined-area field on a listed county is not a suppressed population count. |
| Definition breaks | The [2017 update][pdf17] applies the 2010 standards to new population estimates: Twin Falls, Idaho, changes from micropolitan to metropolitan. April and September 2018 and March 2020 are separate updates in the sequence of [OMB bulletins][bulletins], not three changes of standards. The [2020 standards][standards], published July 16, 2021, first appear in the [July 21, 2023 delineations][changes23]. The [new classification][definitions] uses updated urban population and commuting data. It retains the 50,000-person metropolitan core threshold. The [workbook][workbook] uses Connecticut's new county equivalents ([change notice][changes22]). The [2023 geography notice][changes23] documents discontinuation of the separate New England city and town area geography; those areas were never the county-based memberships in List 1. |
| Size | The six county workbooks total **2,338,230 bytes**, including the preceding release. The largest is March 2020 at **454,656 bytes**. The corresponding six complete bulletins total **13,379,954 bytes**. The largest is July 2015 at **3,969,473 bytes**. These are separate representations, not additional releases. See the [HTTP lengths](#release-inventory). |
| Rate limits | Numerical limits for this client: not stated by the [Census Bureau website][webrobots], [Census Bureau file host][filerobots], [White House robots policy][whrobots], or the [delineation download page][current]. Crawl delays on the Census hosts name other clients. |
| Needs from Luke | None. No key, account, agreement, or manual step for either [working route](#test-responses). No question. |
| Result | **Ready.** The terms pass and both [saved files](#test-responses) contain county memberships. No decision about inclusion, vintage alignment, or treatment of unlisted counties has been made. |

## Release inventory

The [current workbook page][current], [historical workbook page][history], and [Census Bureau index of OMB bulletins][bulletins] give the dates. The byte counts below are `Content-Length` from the [12 HTTP 200 HEAD replies](file-headers.json) on December 2, 2026. A HEAD reply has an empty body; its hash is not the hash of the file. Only the two files in the test-response table were fetched as data. The PDF bulletins cover more than county membership. The [bulletin index][bulletins] labels April 2018 as under 1.0 MB. The file server reports 2,422,873 bytes; the size estimate uses that reply.

| Delineation | Census Bureau county workbook | Bytes | OMB bulletin | Bytes |
|---|---|---:|---|---:|
| July 2015 (preceding) | [list1.xls](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2015/delineation-files/list1.xls) | 428,032 | [OMB Bulletin No. 15-01](https://www.whitehouse.gov/wp-content/uploads/legacy_drupal_files/omb/bulletins/2015/15-01.pdf) | 3,969,473 |
| August 2017 | [list1.xls](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2017/delineation-files/list1.xls) | 428,544 | [OMB Bulletin No. 17-01](https://www.whitehouse.gov/wp-content/uploads/legacy_drupal_files/omb/bulletins/2017/b-17-01.pdf) | 875,619 |
| April 2018 | [list1.xls](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2018/delineation-files/list1.xls) | 429,056 | [OMB Bulletin No. 18-03](https://www.whitehouse.gov/wp-content/uploads/2018/04/OMB-BULLETIN-NO.-18-03-Final.pdf) | 2,422,873 |
| September 2018 | [list1_Sep_2018.xls](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2018/delineation-files/list1_Sep_2018.xls) | 454,144 | [OMB Bulletin No. 18-04](https://www.whitehouse.gov/wp-content/uploads/2018/09/Bulletin-18-04.pdf) | 1,081,436 |
| March 2020 | [list1_2020.xls](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2020/delineation-files/list1_2020.xls) | 454,656 | [OMB Bulletin No. 20-01](https://www.whitehouse.gov/wp-content/uploads/2020/03/Bulletin-20-01.pdf) | 3,335,128 |
| July 2023 | [list1_2023.xlsx](https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx) | 143,798 | [OMB Bulletin No. 23-01](https://www.whitehouse.gov/wp-content/uploads/2023/07/OMB-Bulletin-23-01.pdf) | 1,695,425 |

## Test responses

The probe used the smallest file on each route among the six editions. [Census Bureau List 1][workbook] has 12 columns, a July 2023 title, and a source note after the component rows. [OMB Bulletin No. 17-01][pdf17] has 221 pages. Its update on page 5 names Jerome County and Twin Falls County as the components of area `46300`. Neither response was resaved in another format.

| File | Request | UTC | Status | Bytes | Format | SHA-256 |
|---|---|---|---:|---:|---|---|
| [list1_2023.xlsx](evidence/list1_2023.xlsx) | GET <https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx> | 2026-12-02T22:06:30+00:00 | 200 | 143,798 | Excel workbook | `952c4b1e78acbb54e6ec9412434b7602fedacbf021736351a63c181bdb753629` |
| [b-17-01.pdf](evidence/b-17-01.pdf) | GET <https://www.whitehouse.gov/wp-content/uploads/legacy_drupal_files/omb/bulletins/2017/b-17-01.pdf> | 2026-12-02T22:07:17+00:00 | 200 | 875,619 | PDF | `e513b0c8570a5d280a2dcff367bf02d50796b7a88d5d28f69ace3e9203c28ae3` |

To inspect one address, use `python3 access_test/row_01/probe.py ADDRESS --row 3`. Use `--head` for a size query. After reviewing the current terms and robots directives, `--save NAME` keeps the response and its request metadata without overwriting an earlier file.

## Policy and robots evidence

Each linked file contains the response as served. Its adjacent JSON file records the request. The last row preserves the Census Bureau directory that links to the PDF releases; it is documentation, not a separate license.

| Saved file | Address | UTC | SHA-256 |
|---|---|---|---|
| [census-robots.txt](evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T22:05:34+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [files-robots.txt](evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T22:05:35+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [policies.html](evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T22:05:35+00:00 | `76a55db8a5f8f9d47746feb650325d51ff41035df801859e5f3b1435002baa8c` |
| [open-gov.html](evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T22:05:36+00:00 | `99bd98cc5337ce7634b369866d491e4c7b6f9a441182c6914c40e7bca829d79c` |
| [open-data.html](evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T22:05:35+00:00 | `ed981ebc5f0e0261e33b69292061082c5c4057701b95a4e4700db6a71c72198d` |
| [citation.html](evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T22:05:36+00:00 | `8b71d110c8c5eef25675b6fb484e4f9c827fe5d872a3d3ce5d1473616c02e2e9` |
| [privacy.html](evidence/privacy.html) | <https://www.census.gov/about/policies/privacy.html> | 2026-12-02T22:05:37+00:00 | `815535d1c7b24ada68907f50ed77cddd9883aff67bbb16e0dbf85713327ab281` |
| [privacy-policy.html](evidence/privacy-policy.html) | <https://www.census.gov/about/policies/privacy/privacy-policy.html> | 2026-12-02T22:05:37+00:00 | `23c4094acc53b1d1712bf55cb236014c5312591e63aaf1f45751e334f73c9352` |
| [whitehouse-robots.txt](evidence/whitehouse-robots.txt) | <https://www.whitehouse.gov/robots.txt> | 2026-12-02T22:06:51+00:00 | `44c691a48cb56ed97912daf32352c7de679f4fb2ade725a5cdc91efb7b43e496` |
| [wh-copyright.html](evidence/wh-copyright.html) | <https://www.whitehouse.gov/copyright/> | 2026-12-02T22:06:55+00:00 | `e7b6765fcb1ce6361ef983bd0ce3b96d573f49e2d4fc6a7ad4ad85258eec6cf8` |
| [wh-privacy.html](evidence/wh-privacy.html) | <https://www.whitehouse.gov/privacy/> | 2026-12-02T22:06:55+00:00 | `34b9732f4ecdcccb951da67e59f77d6feb1a8754356a0aee135b1e88fdd32e7d` |
| [omb-bulletins.html](evidence/omb-bulletins.html) | <https://www.census.gov/programs-surveys/metro-micro/about/omb-bulletins.html> | 2026-12-02T22:06:16+00:00 | `241a30eb36b2913f51feff86882da55aee3ae9f117f84002f8a37c36a75157df` |

[geographies]: https://www.census.gov/programs-surveys/metro-micro/geographies.html
[reference]: https://www.census.gov/programs-surveys/metro-micro/geographies/geographic-reference-files.html
[current]: https://www.census.gov/geographies/reference-files/time-series/demo/metro-micro/delineation-files.html
[history]: https://www.census.gov/geographies/reference-files/time-series/demo/metro-micro/historical-delineation-files.html
[method]: https://www.census.gov/programs-surveys/metro-micro/about/delineation-files.html
[definitions]: https://www.census.gov/programs-surveys/metro-micro/about.html
[standards]: https://www.census.gov/programs-surveys/metro-micro/about/omb-standards.html
[bulletins]: https://www.census.gov/programs-surveys/metro-micro/about/omb-bulletins.html
[whindex]: https://www.whitehouse.gov/omb/information-resources/guidance/bulletins/
[review]: https://www.census.gov/programs-surveys/metro-micro/about/masrp.html
[changes22]: https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2022/geography-changes.html
[changes23]: https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2023/geography-changes.html
[workbook]: https://www2.census.gov/programs-surveys/metro-micro/geographies/reference-files/2023/delineation-files/list1_2023.xlsx
[pdf17]: https://www.whitehouse.gov/wp-content/uploads/legacy_drupal_files/omb/bulletins/2017/b-17-01.pdf
[copyright]: https://www.whitehouse.gov/copyright/
[whprivacy]: https://www.whitehouse.gov/privacy/
[open]: https://www.census.gov/about/policies/open-gov.html
[openfiles]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[citation]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
[whrobots]: https://www.whitehouse.gov/robots.txt
