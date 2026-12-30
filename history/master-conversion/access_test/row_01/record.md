# Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk

**Result: Ready.** The Census Bureau serves all three products as public files. The county lists include annual code workbooks as well as the two decennial code lists. The Connecticut crosswalk relates the two sets of county equivalents through county subdivisions. It is not a table of allocation weights. [Annual codes][annual] · [Decennial codes][codes20] · [Boundary change notes][notes] · [County changes and crosswalk][changes20] · [Crosswalk fields][cttxt]

| Field | Finding |
|---|---|
| Row | [1 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [Census county lists, geography change records, and the Connecticut county-to-planning-region crosswalk](../../protocols/candidate_sources.md#geography). |
| Official pages | [Population and Housing Unit Estimates Reference Files][annual]; [vintage folders][years]; [geographic changes in the estimates][timing]; [2010][codes10] and [2020][codes20] code lists; [Geographic Boundary Change Notes][notes]; [2010s][changes10] and [2020s][changes20] county changes. The tables below link to the exact file addresses and policies. |
| Routes | Bulk files. See [file routes](#file-routes). [Annual code file][annual25], [county code lists][codes20], [boundary change notes][notes], and [Connecticut crosswalk][changes20] link to downloads. No API, query form, or manual-only copy of these specific products was identified there. |
| Barrier | None on the [annual code workbook][workbook], [decennial code list][district], [geographic change record][northdakota], and [Connecticut crosswalk][cttxt] routes. The requests below used neither a credential nor a terms button. |
| Terms files | See [policy and robots evidence](#policy-and-robots-evidence). The [policy index][policies] and [open data policy][open] lead to the [public-use statement][cite]. No separate license for the files was found on the [annual][annual25], [decennial][codes20], [change notes][notes], or [crosswalk][changes20] page. |
| Terms result | Pass: attribution. “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government at the Census Bureau][open-gov]. “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” [Public-Use Statement][cite]. This finding concerns file downloads, not the separate [Census Data API agreement][api]. |
| Automated access | The [open data policy][open] points users to the file server. It is silent on automation of these downloads. The [website robots file][robots] says `User-agent: *` followed by `Disallow: /search-results.html`. The [file server robots file][filesrobots] names other agents. It has no wildcard group or group for SubstanceNet. No prohibited path or search page was requested. |
| Attribution wording | “Use the suggested citation if one is provided with the publication, data, code, or tool.” [Citing our Data, Tools, Technical Documents and Research][cite]. The [tested annual workbook][workbook] says “Source: U.S. Census Bureau, Population Division”. A mandatory fixed notice for these files: not stated on the [citation page][cite] or the [product pages][annual25]. |
| Test fetch | Four GET requests returned HTTP 200. See [test responses](#test-responses) for the address, time, path, format, size, and SHA-256 of each. |
| Native geography | [Annual list][workbook]: county or equivalent with two-character state and three-character county FIPS codes, among other summary levels. Definitions generally follow January 1 of the [reference year][timing]. [2010][codes10] and [2020][codes20] Census lists follow those census geographies. The 2020 list also gives a county National Standards code. [Change notes][notes] identify the changed entity and give its code, effective date and submission date. They are not a fixed-vintage county list. The [Connecticut crosswalk][cttxt] gives old and new county codes and old and new subdivision identifiers. It describes the [2022 change][ctyear]. |
| Area covered | [Vintage 2023 workbook][workbook]: 3,222 county-level entries in the 50 states, the District of Columbia, and Puerto Rico. [Decennial list][codes20]: those areas plus American Samoa, Guam, the Northern Mariana Islands, the U.S. Virgin Islands and the U.S. Minor Outlying Islands. The [change notes][notes] describe selected changes in the 50 states, the District of Columbia, Puerto Rico, American Samoa, Guam, the Northern Mariana Islands and the U.S. Virgin Islands. Not every area has a change in every year. [Crosswalk][cttxt]: Connecticut only. |
| Native time step | [Annual codes][annual]: one reference vintage. [Decennial codes][codes20]: one census vintage. [Change notes][notes]: dated events grouped into files by year or span of years. [Crosswalk][changes20]: one transition, not an annual series. |
| First and last period | [Population estimates geography folders][years]: a [1990–2000 file][early] precedes [Vintage 2009][firstannual]; the dated vintage folders then run from 2011 through 2025. [Decennial codes][codes20]: tabs for 2010 and 2020. [Boundary change notes][notes]: first group 1970–1999, last year 2025. [Connecticut crosswalk][changes20]: the change appears in [2022 geography][ctyear]; the [two file copies][ctfiles] are dated September 11, 2023. |
| Collection period held | The [annual reference files][annual] list Vintage 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, and 2025. Distinguish vintage from posting year: the [Vintage 2015 workbook][y15] has a 2016 file date; [Vintage 2016][y16] has a May 2017 file date. Vintage 2015 is the latest annual vintage found with a pre-2017 file date. [2010][codes10] is the preceding decennial list; [2020][codes20] is in range. The [2014–2020 group][bothgroups] contains 2017–2020, not four annual files. [2021, 2022, 2023, 2024 and 2025][noteindex] each have a file. The preceding group wholly before 2017 covers 2011–2013. The original release date and last separate pre-2017 edition of the notes are not stated on the [archive page][bothgroups]. The [Connecticut crosswalk][ctfiles] covers only the [2022 transition][ctyear]; no pre-2017 edition is listed. |
| Release schedule | [Annual estimates codes][years]: subsequent calendar year in recent folders; fixed release day not stated. The [Vintage 2023 workbook][workbook] says “Internet Release Date: July 2024”. [Decennial lists][codes20]: census vintages; release lag not stated. The [national change-note directory][noteindex] dates the 2024 and 2025 files April 1, 2025 and March 10, 2026. Earlier events are in multi-year groups. A fixed lag is not stated. A schedule for the [Connecticut crosswalk][ctfiles] is not stated. |
| Revisions | [Geography guidance][timing] describes corrections, including boundary corrections and geocoding improvements in the estimates. The [2023 geography directory][y23] and [workbook][workbook] identify the served edition, not a revision log. [Change notes][notes] include code and name corrections. The text does not claim that all historical versions of the files survive. Provisional or final flags for the [annual codes][annual], [decennial codes][codes20], [change files][notes], and [crosswalk rows][cttxt]: not stated. |
| History kept | Older [annual workbooks][years], [decennial lists][codes10] and [change-note groups][noteindex] remain accessible. The [Connecticut directory][ctfiles] lists one text file and one workbook. A retention period or guarantee that earlier editions within a vintage remain available is not stated on those indexes. |
| Suppression | A statistical suppression rule or marker is not stated for the [annual codes][annual25], [decennial codes][codes20], [change notes][notes], or [crosswalk][cttxt]. The [change notes][notes] say the ANSI code is absent in records between 2000 and 2013. That is missing code information, not a suppressed count. |
| Definition breaks | The [2010s county changes][changes10] give January 2, 2019 for the split of Valdez-Cordova Census Area (02-261) into Chugach (02-063) and Copper River (02-066). Connecticut replaced eight historical counties with nine planning regions in [2022 geography][ctyear]. The [crosswalk][cttxt] has 174 subdivision records and 19 distinct old/new county pairs. Five rows have `COUSUBFP` `00000`. There is a glossary after the records. Applying the change by calendar year alone would be unsafe: “Neither the effective date nor the submittal date can be used to always determine when a change was applied to the geographic database or to determine the yearly product first showing the change.” [Geographic Boundary Change Notes][notes]. |
| Size | About 21 MiB for one national representation per release, including preceding files; this is a transfer estimate, not a filter. The eleven [2015–2025 annual workbooks][years] total about 19.1 MiB from their directory sizes. The [two national decennial files][codesindex20] are about 124 KiB (2020) and [92 KiB (2010)][codesindex10]. [National change files][noteindex] for 2011–2013, 2014–2020 and 2021–2025 total about 1.6 MiB. The [Connecticut text file][cttxt] is 22,091 bytes. The largest workbook in this estimate is [Vintage 2021][y21] at about 2.0 MiB. Among the alternate formats the [Vintage 2015 text file][y15] is about 2.7 MiB. State copies, parallel formats and documentation are not counted twice in the estimate. |
| Rate limits | A limit for this client is not stated in the [website robots file][robots], the [file server robots file][filesrobots], or the [bulk access guidance][open]. Crawl delays there name other agents. |
| Needs from Luke | None for the [tested file routes](#test-responses). No credential or manual step. No question. |
| Result | **Ready.** Terms pass and the [saved responses](#test-responses) contain data. This is not a decision to include row 1 in the fixed source list. |

## File routes

| Product | Bulk route and coverage |
|---|---|
| Annual county lists | Each [Population and Housing Unit Estimates Reference Files vintage][annual] links to a page such as [2025 Population Estimates FIPS Codes][annual25]. Use the **State, County, Minor Civil Division, and Incorporated Place** file, not the state-only list. The [archive][years] holds the annual `all-geocodes-vYYYY.xlsx` files. [Vintage 2015][y15] also has text. No other estimates variables were requested. |
| Decennial county lists | National text files: [2010](https://www2.census.gov/geo/docs/reference/codes/files/national_county.txt) and [2020](https://www2.census.gov/geo/docs/reference/codes2020/national_county2020.txt). Both [2010][codes10] and [2020][codes20] also offer files by state or equivalent area. |
| Geography change records | National and state text files are linked in the [annual and grouped change notes][notes]. Example: [national 2014–2020](https://www2.census.gov/geo/docs/reference/bndrychange/national_gcn_2014_2020.txt). [County Changes, 2010s][changes10] and [County Changes, 2020s][changes20] also publish the selected county changes as HTML. The files can contain non-county entities. The [2025 test][northdakota] is a township change. |
| Connecticut county-to-planning-region crosswalk | The [County Changes page][changes20] links the **Connecticut County to County Subdivision Crosswalk** as [text][cttxt] and [Excel](https://www2.census.gov/geo/docs/reference/ct_change/ct_cou_to_cousub_crosswalk.xlsx). The machine-readable text fields identify the historical county and the planning region for each subdivision. Neither population nor area is a field. |

## Policy and robots evidence

The links in the first column open the original response bytes. The adjacent `.json` files record the request metadata. The SHA-256 values apply to the responses, not the metadata.

| Saved file | Request address | UTC | SHA-256 |
|---|---|---|---|
| [census-robots.txt](evidence/census-robots.txt) | <https://www.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [citation.html](evidence/citation.html) | <https://www.census.gov/about/policies/citation.html> | 2026-12-02T21:43:19+00:00 | `57fc505296550fa204f2aef22e9c1fc0e54553f9b8e3e6fb2f3d7223c8199137` |
| [files-robots.txt](evidence/files-robots.txt) | <https://www2.census.gov/robots.txt> | 2026-12-02T21:43:01+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [open-data.html](evidence/open-data.html) | <https://www.census.gov/topics/research/research-transparency-public-access/open-data.html> | 2026-12-02T21:46:43+00:00 | `93d00da45a86668b8aa8a101f3c934e2bc90a4c89826eb858f59429da626812a` |
| [open-gov.html](evidence/open-gov.html) | <https://www.census.gov/about/policies/open-gov.html> | 2026-12-02T21:43:20+00:00 | `d852565863684ce5a7f9f9d97d620cd40499889b16cd4e9e49f5d307173c0f71` |
| [policies.html](evidence/policies.html) | <https://www.census.gov/about/policies.html> | 2026-12-02T21:46:40+00:00 | `64a9b8fa19800f7f0083c7fbf9f53338f5b210cca76c1ee12b676f72dbaeae84` |
| [privacy-policy.html](evidence/privacy-policy.html) | <https://www.census.gov/about/policies/privacy/privacy-policy.html> | 2026-12-02T21:46:41+00:00 | `165c8c14378c92c8fa6f9d7068ff29e068b8e5ef9b0e492d457c5a09489bd4d3` |
| [privacy.html](evidence/privacy.html) | <https://www.census.gov/about/policies/privacy.html> | 2026-12-02T21:43:18+00:00 | `382632d574bf7403d175ee6946c26244ff468753e1846e7ba01069f8a4e32668` |

## Test responses

`probe.py` makes one request at a time. For example, `python3 access_test/row_01/probe.py https://www2.census.gov/geo/docs/reference/codes2020/cou/st11_dc_cou2020.txt` displays the small county list. Before any new data request, check both hosts’ current robots files and the current policies listed above. `--save NAME` saves the unmodified response and its metadata under `evidence/`. It does not replace a saved file. The program uses the Python standard library (tested with Python 3.12.3).

| Saved file | Request address | UTC | HTTP | Bytes | Format | SHA-256 |
|---|---|---|---|---:|---|---|
| [all-geocodes-v2023.xlsx](evidence/all-geocodes-v2023.xlsx) | GET <https://www2.census.gov/programs-surveys/popest/geographies/2023/all-geocodes-v2023.xlsx> | 2026-12-02T21:47:22+00:00 | 200 | 1,729,934 | Excel workbook | `b6d1cbdfd93a5536f7f210cb959b2286b8594a715e49f8d51e14aabb4027c25d` |
| [ct_cou_to_cousub_crosswalk.txt](evidence/ct_cou_to_cousub_crosswalk.txt) | GET <https://www2.census.gov/geo/docs/reference/ct_change/ct_cou_to_cousub_crosswalk.txt> | 2026-12-02T21:47:22+00:00 | 200 | 22,091 | Pipe-delimited text | `13ad002564e30e6dcd1df112fdaa985f2cd0cdb908f7f3017cd2723db294cff8` |
| [st11_dc_cou2020.txt](evidence/st11_dc_cou2020.txt) | GET <https://www2.census.gov/geo/docs/reference/codes2020/cou/st11_dc_cou2020.txt> | 2026-12-02T21:47:22+00:00 | 200 | 105 | Pipe-delimited text | `d7dac1168dac21bd7ef57edd8b1df74e2eec9cfe2d188ee550736914b96bc027` |
| [st38_nd_gcn_2025.txt](evidence/st38_nd_gcn_2025.txt) | GET <https://www2.census.gov/geo/docs/reference/bndrychange/st38_nd_gcn_2025.txt> | 2026-12-02T21:47:38+00:00 | 200 | 289 | Pipe-delimited text | `c7b41a2f023299be93fe6b1005d1202964fd47613eb00dd1c1a3bfd740cb3374` |

## Annual file inventory

These are file-server dates, not assumed release dates. Vintage 2016 through Vintage 2024 have file dates within January 2017 through December 2025. Vintage 2025 describes an in-period geography but has a 2026 file date.

| Vintage | Census Bureau file directory | Date on workbook listing | Approximate workbook size |
|---|---|---|---:|
| 2015 | <https://www2.census.gov/programs-surveys/popest/geographies/2015/> | 2016-09-06 | 1.9 MiB |
| 2016 | <https://www2.census.gov/programs-surveys/popest/geographies/2016/> | 2017-05-25 | 1.7 MiB |
| 2017 | <https://www2.census.gov/programs-surveys/popest/geographies/2017/> | 2018-05-24 | 1.7 MiB |
| 2018 | <https://www2.census.gov/programs-surveys/popest/geographies/2018/> | 2019-05-23 | 1.7 MiB |
| 2019 | <https://www2.census.gov/programs-surveys/popest/geographies/2019/> | 2020-05-21 | 1.7 MiB |
| 2020 | <https://www2.census.gov/programs-surveys/popest/geographies/2020/> | 2021-05-27 | 1.7 MiB |
| 2021 | <https://www2.census.gov/programs-surveys/popest/geographies/2021/> | 2022-05-26 | 2.0 MiB |
| 2022 | <https://www2.census.gov/programs-surveys/popest/geographies/2022/> | 2023-08-22 | 1.7 MiB |
| 2023 | <https://www2.census.gov/programs-surveys/popest/geographies/2023/> | 2024-07-09 | 1.6 MiB |
| 2024 | <https://www2.census.gov/programs-surveys/popest/geographies/2024/> | 2025-08-08 | 1.7 MiB |
| 2025 | <https://www2.census.gov/programs-surveys/popest/geographies/2025/> | 2026-05-14 | 1.7 MiB |

[annual]: https://www.census.gov/programs-surveys/popest/geographies/reference-files.html
[years]: https://www2.census.gov/programs-surveys/popest/geographies/
[early]: https://www2.census.gov/programs-surveys/popest/geographies/1990-2000/
[firstannual]: https://www2.census.gov/programs-surveys/popest/geographies/2009/
[annual25]: https://www.census.gov/geographies/reference-files/2025/demo/popest/2025-fips.html
[y15]: https://www2.census.gov/programs-surveys/popest/geographies/2015/
[y16]: https://www2.census.gov/programs-surveys/popest/geographies/2016/
[y21]: https://www2.census.gov/programs-surveys/popest/geographies/2021/
[y23]: https://www2.census.gov/programs-surveys/popest/geographies/2023/
[timing]: https://www.census.gov/programs-surveys/popest/guidance-geographies/geographic-changes.html
[codes10]: https://www.census.gov/library/reference/code-lists/ansi.2010.html#cou
[codes20]: https://www.census.gov/library/reference/code-lists/ansi.html#cou
[codesindex10]: https://www2.census.gov/geo/docs/reference/codes/files/
[codesindex20]: https://www2.census.gov/geo/docs/reference/codes2020/
[notes]: https://www.census.gov/programs-surveys/geography/technical-documentation/boundary-change-notes.html
[bothgroups]: https://www.census.gov/programs-surveys/geography/technical-documentation/boundary-change-notes.2011-2020.html
[noteindex]: https://www2.census.gov/geo/docs/reference/bndrychange/
[changes10]: https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.2010.html
[changes20]: https://www.census.gov/programs-surveys/geography/technical-documentation/county-changes.html
[ctyear]: https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2022/geography-changes.html
[ctfiles]: https://www2.census.gov/geo/docs/reference/ct_change/
[workbook]: https://www2.census.gov/programs-surveys/popest/geographies/2023/all-geocodes-v2023.xlsx
[district]: https://www2.census.gov/geo/docs/reference/codes2020/cou/st11_dc_cou2020.txt
[northdakota]: https://www2.census.gov/geo/docs/reference/bndrychange/st38_nd_gcn_2025.txt
[cttxt]: https://www2.census.gov/geo/docs/reference/ct_change/ct_cou_to_cousub_crosswalk.txt
[policies]: https://www.census.gov/about/policies.html
[open]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[open-gov]: https://www.census.gov/about/policies/open-gov.html
[cite]: https://www.census.gov/about/policies/citation.html
[api]: https://www.census.gov/data/developers/about/terms-of-service.html
[robots]: https://www.census.gov/robots.txt
[filesrobots]: https://www2.census.gov/robots.txt
