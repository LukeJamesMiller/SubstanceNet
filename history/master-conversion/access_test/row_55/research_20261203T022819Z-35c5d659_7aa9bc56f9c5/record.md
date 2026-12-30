# Row 55: ACS county-to-county commuting flows

**Result: Ready.** The Census Bureau's public file route returned the original 2016–2020 residence-sorted workbook. It contains 122,335 published flow rows. Earlier numeric releases were header-checked only. The edition title is a survey period, not proof of a publication date. [Commuting Flows index][index] · [2016–2020 workbook receipt](evidence/test2020-r.json)

| Field | Finding |
|---|---|
| Row | 55 in [candidate sources](../../../protocols/candidate_sources.md#flows-and-edges). |
| Source | ACS county-to-county commuting flows. The Census Bureau calls its series [Commuting Flows][index]. |
| Official pages | [Commuting topic][main], [Commuting Flows index][index], [Commuting tables][tables], [Metropolitan and Micropolitan Statistical Areas tables][metro], [2006–2010 edition][edition2010], [2009–2013 edition][edition2013], [2011–2015 edition][edition2015], [2016–2020 edition][edition2020], [2006–2010 working paper][paper], [ACS geography guidance][geography], [Connecticut geography changes][ct], and [2025 ACS release page][releases2025]. See also the [policy and robots addresses](#reused-policy-and-robots-evidence). |
| Routes | Public XLSX bulk files on `www2.census.gov`. The [inventory](#release-inventory) lists the official URLs. The [product index][index] and edition pages are discovery pages for these downloads. They do not list an API, web-form query, or manual-only route for this product. The standard ACS tables do not substitute for this custom product. |
| Barrier | None for the [public workbook route][file2020r]. The numerical test and all seven workbook HEAD requests needed no key, consent, account, or payment. |
| Terms files | See the [reused policy and robots evidence](#reused-policy-and-robots-evidence) for exact paths, source addresses, UTC retrieval times and hashes. The [product index][index], edition pages, and [tested workbook][file2020r] provide no separate license or file-specific reuse condition. Census Data API terms were not used or accepted. |
| Terms result | **Pass: attribution.** “The U.S. Census Bureau publishes its data as open data, meaning it is freely available for use and re-use by the public.” [Open Government][open]. “Data users who create their own estimates using data from disseminated tables and other data should cite the Census Bureau as the source of the original data only.” [Citing Census Bureau Data][cite]. |
| Automated access | The [website robots file][webrobots] lists `User-agent: *` with `Disallow: /search-results.html` before named agent groups. The [download-host robots file][filerobots] has no group matching `SubstanceNet-collector` and no wildcard group. Neither bars the recorded addresses. The [open-data guidance][guidance] and [product index][index] state no further rule for automated public file requests. |
| Attribution wording | “Use the suggested citation if one is provided with the publication, data, code, or tool.” [Citing Census Bureau Data][cite]. The [2016–2020 workbook][file2020r] ends with “Source: U.S. Census Bureau, 2016-2020 American Community Survey.” Keep the edition and table identifier with the source credit. “Conclusions drawn from any analysis of these data are the sole responsibility of the performing party.” [Citing Census Bureau Data][cite]. |
| Test fetch | GET [2016–2020 Table 1][file2020r] at `2026-12-03T04:15:26.467934+00:00`. HTTP 200. 6,082,366 bytes. XLSX. [Unmodified response](evidence/test2020-r.response), SHA-256 `1dbf52bede8af185ec487e193903e19332c9633cbb3da689afcc382fef7317ee`. [Receipt](evidence/test2020-r.json). Row 10 publishes a worker estimate of 8 and margin of error of 12 for Autauga County, Alabama, residence to Baldwin County, Alabama, workplace. The source codes are preserved as `01` / `001` and `001` / `003`, respectively. |
| Native geography | Residence county or equivalent to primary workplace county or equivalent, as a directed pair. [Commuting Flows index][index] and [2016–2020 Table 1][file2020r]. The workbook labels both ends with state and county FIPS fields. Residence state codes are two-character text; coded workplace state values are three-character text (for example, `001` for Alabama). County codes at both ends are three characters. Some workplace labels are not counties. The workbook explicitly uses Connecticut planning regions, which are a [2022 geography change][ct] despite the 2020 survey endpoint. The full boundary cutoff for other jurisdictions and older workbooks is not stated in the [edition documentation](#release-inventory). |
| Area covered | [Edition pages](#release-inventory) name the United States and Puerto Rico. The [tested workbook][file2020r] verifies all 50 states, the District of Columbia and Puerto Rico on both county-coded ends. Puerto Rico has 78 municipio codes at each end. Other U.S. territories are not listed among the county-coded jurisdictions. The workbook also has 263 Canada, 141 Mexico and 897 “Other workplace outside of the U.S.” records by residence county. |
| Native time step | One published estimate per pair per five-year ACS survey window, with a 90 percent margin of error. The [workbook][file2020r] says “Universe: Workers 16 years and over.” The [product index][index] says these are not annual ACS products. |
| First and last period | The [working-paper page][paper] identifies 2006–2010 as the first ACS county-level flow release. The latest edition listed in the [Commuting Flows index][index] and [Commuting tables][tables] is 2016–2020. The index lists earlier decennial products, back to 1990, but those are not ACS estimates. No 2021–2025 commuting-flow edition was verified. |
| Collection period held | There are observations for 2017–2020 only within the 2016–2020 pooled estimate, not separate annual records. The [inventory](#release-inventory) distinguishes survey windows and publication evidence. The current copies of 2011–2015 and 2016–2020 have 2018 and 2023 file timestamps. The 2009–2013 interim workbooks have a 2017 file timestamp; the original first-publication date is unverified. The 2006–2010 edition is the latest regular edition verified to exist before 2017. It was documented in January 2013, and its posted file has a June 2016 timestamp. Whether the 2009–2013 interim workbook first appeared before 2017 remains unresolved. No separate county-to-county flow covering 2021–2025 was found in the product indexes. |
| Release schedule | The [product index][index] says the Census Bureau produces tables for metropolitan and micropolitan area delineations every five years using non-overlapping five-year ACS estimates. It also describes occasional interim projects. A fixed publication month and lag are not stated. The 2016–2020 workbook itself was created in March 2023 and modified in June 2023, based on internal metadata. These are not first-publication dates. “October (x2)” in the [candidate list](../../../protocols/candidate_sources.md#flows-and-edges) is the notebook origin, not a release schedule. |
| Revisions | A revision policy, revision history, and provisional or final labels are not stated in the [product index][index] or [edition pages](#release-inventory). `Last-Modified` and the workbook's internal creation and modification dates do not establish first posting or revision history. |
| History kept | Four ACS survey windows are listed in the [product index][index]. All four have a working workbook header. The index also preserves the listings for the distinct 1990 and 2000 decennial products. Retention of superseded copies of the same ACS edition is not stated. |
| Suppression | The [workbook][file2020r] identifies disclosure avoidance review `CBDRB-FY23-0183` and links the [2020 ACS accuracy documentation][accuracy]. No flow-specific suppression rule or marker is stated in the workbook or on the [edition page][edition2020]. All 122,335 published rows have numerical estimates and margins; the smallest published estimate is 1. Blank workplace codes appear on the non-county workplace records. Do not interpret absent pairs or blank workplace identifiers as observed numerical zeros. The linked accuracy PDF was identified from the workbook, not downloaded or reviewed. |
| Definition breaks | [2016–2020 Table 1][file2020r] explicitly uses nine Connecticut planning regions. The [geography notice][ct] documents the change from eight historical counties in 2022. The survey window alone is not a reliable geography label. The data test also shows the workplace-code width and non-county destinations described above; those features have not been checked in earlier workbooks or Table 2. Further flow-specific method breaks are not stated in the reviewed [edition pages](#release-inventory). |
| Size | Two alternate-sort county tables total 12,267,908 bytes for 2016–2020 and 14,225,423 bytes for 2011–2015: 26,493,331 bytes together. Including the 2009–2013 interim all-worker table gives 38,008,010 bytes. The two 2006–2010 all-worker county tables add 14,841,742 bytes. The largest of these seven files is the 11,514,679-byte 2009–2013 Table 1, tested by HEAD only. These are the all-worker county-table sizes, not a decision to collect both sorts and not an estimate for the other geographic or mode tables linked on the same pages. See [individual receipts](#release-inventory). |
| Rate limits | No numerical request limit applicable to this client is stated in the [website robots][webrobots], [download-host robots][filerobots], [open-data guidance][guidance], or [product index][index]. Download-host crawl delays name other agents. The probe issued serial requests with pauses. |
| Needs from Luke | None for the [passing file route][file2020r]. No credentials, environment variable, agreement, or manual download. If selected, selection of a representation for alternate sorts, periods, identifier widths, and non-county destinations remains a construction issue. |
| Result | **Ready.** [Public-file terms](#reused-policy-and-robots-evidence) pass. The [workbook test](#checks-and-follow-up) returned real estimates. First-publication dates and older geography definitions still need verification. |

## Release inventory

The table inventories all-worker county-to-county files, not county/MCD tables or a travel-mode breakdown. The [2009–2013 edition][edition2013] separately links a county table by travel mode and two county/MCD tables. The [2011–2015 edition][edition2015] and [2006–2010 edition][edition2010] also link county/MCD tables. These are not alternate routes to the all-worker county file. Nothing in this access test decides the collection scope. Residence and workplace sorting are publisher labels; equality of the two sorts was not numerically tested.

| Survey window | Table | File | Receipt | Advertised bytes | File Last-Modified date (UTC) |
|---|---|---|---|---:|---|
| [2006–2010][edition2010] | Table 1, residence sort | [XLSX][file2010r] | [HEAD](evidence/file2010-r.json) | 7,529,983 | 2016-06-07 |
| [2006–2010][edition2010] | Table 2, workplace sort | [XLSX][file2010w] | [HEAD](evidence/file2010-w.json) | 7,311,759 | 2016-06-07 |
| [2009–2013][edition2013] | Table 1, interim all-worker table | [XLSX][file2013] | [HEAD](evidence/file2013.json) | 11,514,679 | 2017-04-20 |
| [2011–2015][edition2015] | Table 1, residence sort | [XLSX][file2015r] | [HEAD](evidence/file2015-r.json) | 7,046,877 | 2018-11-14 |
| [2011–2015][edition2015] | Table 2, workplace sort | [XLSX][file2015w] | [HEAD](evidence/file2015-w.json) | 7,178,546 | 2018-11-14 |
| [2016–2020][edition2020] | Table 1, residence sort | [XLSX][file2020r] | [HEAD](evidence/file2020-r.json), [GET](evidence/test2020-r.json) | 6,082,366 | 2023-06-30 |
| [2016–2020][edition2020] | Table 2, workplace sort | [XLSX][file2020w] | [HEAD](evidence/file2020-w.json) | 6,185,542 | 2023-06-30 |

The titles on publisher pages are survey-period labels. The 2016–2020 landing page displays “June 2020,” inconsistent with the file metadata if interpreted as the posted workbook's publication date. The other edition pages display “2015,” “2013,” and “2010.” These strings are not treated as first-publication dates. The [January 2013 working-paper page][paper] independently attests to the 2006–2010 product before the collection period. The [2025 ACS release page][releases2025] documents standard ACS releases, not a later commuting-flow product.

## Reused policy and robots evidence

The agency policies and robots rules were already captured for [row 4](../../row_04/record.md) on the same hosts. The current check verified their saved bytes against the earlier receipt hashes. The policies apply to public Census Bureau files, not to the Census Data API agreement.

| Saved file | Address | Retrieved (UTC) | SHA-256 |
|---|---|---|---|
| [census-robots.txt](../../row_04/evidence/census-robots.txt) | [Website robots][webrobots] | 2026-12-02T22:12:16+00:00 | `3e644e79e72fc4eb5fd91d3d35f26fee38a05c13ffb9f36918606c1ca08f3871` |
| [files-robots.txt](../../row_04/evidence/files-robots.txt) | [File-host robots][filerobots] | 2026-12-02T22:12:16+00:00 | `556079bfdc70dd9a582e93f15d6ce906c00338960ece05ef6126e29ada018627` |
| [policies.html](../../row_04/evidence/policies.html) | [Census Bureau policies][policies] | 2026-12-02T22:12:31+00:00 | `adc7bdb0071b359cebe92198be11b076a8639fc1e63b113fbd1648b0515d1120` |
| [open-gov.html](../../row_04/evidence/open-gov.html) | [Open Government][open] | 2026-12-02T22:12:37+00:00 | `d8684ec0f949327dd39e0484ab9c006a875df6002a886a44fb8b8c1e96d4a2f7` |
| [open-data.html](../../row_04/evidence/open-data.html) | [Open data guidance][guidance] | 2026-12-02T22:12:35+00:00 | `6874410fc776c7291eb01a1ee7a2847930c9703d1200978c8ab67fe487d5aaf9` |
| [citation.html](../../row_04/evidence/citation.html) | [Citing Census Bureau Data][cite] | 2026-12-02T22:12:38+00:00 | `799b93deac114ef8cf7388545b0b17cd9f210004ff3674cde173df33c710361c` |

## Checks and follow-up

The [check output](checks.txt) records seven HTTP 200 header replies, fifteen HTTP 200 GETs, and two HTTP 404 GETs. The failed addresses were the [alternate table-index lead](evidence/table-index.json) and [guessed 2021–2025 edition lead](evidence/vintage2025-lead.json). Those replies do not establish that a later product will never appear. The official index, general commuting tables, [2020 directory receipt](evidence/dir2020.json), [2015 directory receipt](evidence/dir2015.json), and [2013 directory receipt](evidence/dir2013.json) worked. Every request has a receipt under [evidence](evidence/).

The initial optional `openpyxl` availability check failed because that module is not installed. The repeated checks instead use the standard library. The initial workbook shape assertion rejected the unexpected three-character workplace state codes. A subsequent diagnostic also found blank code cells. The revised check validates the raw distinctions without altering values. It found 122,335 distinct directed keys, including 121,034 county-coded flows. The 3,222 rows with the same state and county names on both ends were not excluded. There are 1,301 destination rows without a workplace county code. The workbook's 12 archive members passed the ZIP integrity check. Both Connecticut ends use nine planning regions. See the [check program](check.py) and [result](checks.txt).

The 24 fields are populated with official links, evidence or explicit unknowns. The original data GET followed passing terms and has a recorded body; each HEAD has a header receipt. The local check verified all saved body hashes and the six reused policy hashes. No saved response exceeds 10 MB. The import scan found no credential-pattern matches in the artifacts or decoded workbook members. No owner question is needed for this row. Global summary and access-record counts are for the coordinator to check.

If selected, seek dated first-release notices, especially for the 2009–2013 interim edition. Confirm geography and suppression or absence semantics from edition documentation and the [accuracy link][accuracy]. Check the alternate sort and earlier files without assuming common coding or duplicate contents. Keep raw codes and non-county rows as published. Do not create annual values, reinterpret blank identifiers, or construct graph edges in the access test.

[index]: https://www.census.gov/topics/employment/commuting/guidance/flows.html
[main]: https://www.census.gov/topics/employment/commuting.html
[tables]: https://www.census.gov/topics/employment/commuting/data/tables.html
[metro]: https://www.census.gov/programs-surveys/metro-micro/data/tables.html
[edition2010]: https://www.census.gov/data/tables/2010/demo/metro-micro/commuting-employment-2010.html
[edition2013]: https://www.census.gov/data/tables/time-series/demo/commuting/commuting-flows.html
[edition2015]: https://www.census.gov/data/tables/2015/demo/metro-micro/commuting-flows-2015.html
[edition2020]: https://www.census.gov/data/tables/2020/demo/metro-micro/commuting-flows-2020.html
[paper]: https://www.census.gov/library/working-papers/2013/acs/2013-McKenzie.html
[geography]: https://www.census.gov/programs-surveys/acs/geography-acs/geography-boundaries-by-year.html
[ct]: https://www.census.gov/programs-surveys/acs/technical-documentation/table-and-geography-changes/2022/geography-changes.html
[releases2025]: https://www.census.gov/programs-surveys/acs/news/data-releases/2025/release.html
[accuracy]: https://www2.census.gov/programs-surveys/acs/tech_docs/accuracy/MultiyearACSAccuracyofData2020.pdf
[file2010r]: https://www2.census.gov/programs-surveys/demo/tables/metro-micro/2010/commuting-employment-2010/table1.xlsx
[file2010w]: https://www2.census.gov/programs-surveys/demo/tables/metro-micro/2010/commuting-employment-2010/table2.xlsx
[file2013]: https://www2.census.gov/programs-surveys/commuting/tables/time-series/commuting-flows/table1.xlsx
[file2015r]: https://www2.census.gov/programs-surveys/demo/tables/metro-micro/2015/commuting-flows-2015/table1.xlsx
[file2015w]: https://www2.census.gov/programs-surveys/demo/tables/metro-micro/2015/commuting-flows-2015/table2.xlsx
[file2020r]: https://www2.census.gov/programs-surveys/demo/tables/metro-micro/2020/commuting-flows-2020/table1.xlsx
[file2020w]: https://www2.census.gov/programs-surveys/demo/tables/metro-micro/2020/commuting-flows-2020/table2.xlsx
[policies]: https://www.census.gov/about/policies.html
[open]: https://www.census.gov/about/policies/open-gov.html
[guidance]: https://www.census.gov/topics/research/research-transparency-public-access/open-data.html
[cite]: https://www.census.gov/about/policies/citation.html
[webrobots]: https://www.census.gov/robots.txt
[filerobots]: https://www2.census.gov/robots.txt
