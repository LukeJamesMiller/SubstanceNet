# NCHS Urban-Rural Classification Scheme for Counties

**Ready.** The [2013 workbook][xlsx] has 3,149 distinct county identifiers. The [2023 CSV][csv] has 3,156 distinct state-and-county pairs. Both supply a class for every listed record. Connecticut's 2023 rows include both counties and planning regions. [Q-008](../../QUESTIONS.md#q-008-ruled) authorizes use and public redistribution of these two files. It does not establish their publication dates.

| Field | Finding |
|---|---|
| Row | [7 in the candidate list](../../protocols/candidate_sources.md#geography). |
| Source | [NCHS Urban-Rural Classification Scheme for Counties](../../protocols/candidate_sources.md#geography), from the National Center for Health Statistics. The [CDC catalog][cdc-query] distinguishes the county classification from mortality statistics reported by class. |
| Official pages | The [classification page][product] and [materials policy][materials] each returned HTTP 403. The [CDC catalog][cdc-query] cites the [earlier classification page][old] and the [2013 methodology report][report13]. The [route search](#route-search) lists the other documentation checked. |
| Routes | **Bulk files:** CDC answered at the [2023 CSV][csv] and [2013 workbook][xlsx] addresses supplied in [Q-004](../../QUESTIONS.md#q-004-ruled). **API:** the [CDC catalog API][cdc-query] supplies metadata, not this lookup. No other file, supplying API, or query form was verified in the [route search](#route-search). |
| Barrier | None for the [two file GETs](#county-assignment-file-tests). No credential, consent form or manual step. The failed documentation requests do not block the file route under [Q-008](../../QUESTIONS.md#q-008-ruled). |
| Terms files | The [Q-004 replies](#file-and-page-checks-under-q-004) include two robots replies and the two refused public pages with addresses, times, and hashes. The [earlier robots table](#robots-replies) lists nine other inspections. The [data portal terms path](requests/catalog-terms.json) returned HTTP 404. No applicable license text was obtained or agreement accepted. |
| Terms result | **Authorized by Luke for these two files** ([Q-008](../../QUESTIONS.md#q-008-ruled)). The [materials policy][materials] and [classification page][product] returned HTTP 403. No deciding license sentence could be read. This is not a silent-terms or public-domain finding. |
| Automated access | The [CDC website robots reply](requests/q004-web-robots.json) was HTTP 403, which sets no robots rule under [Q-002](../../QUESTIONS.md#q-002-ruled). The [file server][files-robots] says “# Discourage any crawling or indexing” and “Disallow: /”. There is no `User-agent:` group to which the directive applies. Only the two exact file addresses were checked, without crawling or indexing. File-specific terms on automation remain unverified. The [CDC catalog][data-robots] and [HHS catalog][hhs-robots] specify “Crawl-delay: 1”. |
| Attribution wording | File-specific wording: not stated in the [2013 workbook][xlsx] or [2023 CSV][csv]. The [materials policy][materials] and [classification page][product] returned denial pages. Use the [file citations below](#citation-and-release-information). Do not imply CDC endorsement. |
| Test fetch | Both [direct GETs](#county-assignment-file-tests) returned HTTP 200. The 2013 Excel workbook was 180,735 bytes. The 2023 CSV was 160,645 bytes. The saved response lengths match the [earlier HEAD replies](#file-and-page-checks-under-q-004). |
| Native geography | County and county equivalent. The [2013 workbook][xlsx] supplies a numeric `FIPS code`; the [2023 CSV][csv] supplies `STFIPS` and `CTYFIPS` separately. The records do not represent one uniform set of 2023 county boundaries. See the [Connecticut check](#county-assignment-file-tests). |
| Area covered | All 50 states and the District of Columbia in both the [2013 workbook][xlsx] and [2023 CSV][csv]. No U.S. territory appears in either file. Counts refer to distinct published identifiers, not mutually exclusive county boundaries. |
| Native time step | Scheme edition, not year of observation. The [2013 workbook][xlsx] also supplies 2006 and 1990-based classification columns. The [2023 CSV][csv] has one classification column, `CODE2023`. |
| First and last period | The approved [workbook][xlsx] and [CSV][csv] are the 2013 and 2023 editions. The earliest class column found is “1990-based code” in the workbook. A column is not a separately tested release. The [classification page][product] was unavailable for a full publication chronology. |
| Collection period held | One identified edition **labeled** within 2017–2025 ([2023][csv]) and one labeled before January 2017 ([2013][xlsx]). The [classification page][product] was refused. Calendar publication dates and a complete inventory of releases dated within and before the period are unverified. Neither file gives an annual series for 2017–2025. |
| Release schedule | Frequency, release dates and lag: not stated in the [2013 workbook][xlsx] or [2023 CSV][csv]. The [available timestamps](#citation-and-release-information) describe file creation or modification, not publication of an edition. |
| Revisions | Not stated in the [2013 workbook][xlsx] or [2023 CSV][csv]. Neither has a provisional/final column. A “Past-Version” filename does not date any correction. The [release page][product] returned HTTP 403. |
| History kept | The [2013 workbook][xlsx] remains accessible alongside the [2023 CSV][csv]. The workbook retains earlier class columns. Whether CDC keeps each superseded file version is not stated in the [available evidence](#citation-and-release-information). |
| Suppression | No suppression rule stated in the [2013 workbook][xlsx] or [2023 CSV][csv]. Every current-edition class is present in both. Literal periods in older-class or population columns and empty population or title cells are [observed markers](#county-assignment-file-tests), not evidence of suppression. |
| Definition breaks | The [2013 workbook][xlsx] lists eight Connecticut counties. The [2023 CSV][csv] lists both those eight and nine planning regions. Both editions use codes 1–6. Exact thresholds and changes in method were not verified: the [classification page][product] and the [2013 methodology request](requests/methodology-2013.json) returned HTTP 403. |
| Size | The [two files](#county-assignment-file-tests) total 341,380 bytes. The 2013 workbook is the larger at 180,735 bytes. Sizes are measured response bodies, not estimates for any unidentified release. |
| Rate limits | The [CDC catalog][data-robots] and [HHS catalog][hhs-robots] each set a one-second crawl delay for `User-agent: *`. The [file server robots reply](evidence/q004-file-robots.txt) states no numerical limit. File-specific limits on the [classification page][product] are unverified. |
| Needs from Luke | None. [Q-004](../../QUESTIONS.md#q-004-ruled) supplies the addresses. [Q-008](../../QUESTIONS.md#q-008-ruled) authorizes both file tests, use and public redistribution without another permission request or manual documentation copy. |
| Result | **Ready.** The [two validated county assignment files](#county-assignment-file-tests) are available under [Q-008](../../QUESTIONS.md#q-008-ruled). The documentation gaps do not affect this access result. |

## County assignment file tests

[Q-008](../../QUESTIONS.md#q-008-ruled) approves the two original files. The [file probe](probe_approved_files.py) read the earlier file-server robots reply and the two documentation refusals. It requested only the named files. It sent the User-Agent in [Q-002](../../QUESTIONS.md#q-002-ruled), with no credential. Both responses fit below 10 MB.

| GET address | Retrieved (UTC) | HTTP | File format | Bytes | Original response and metadata | SHA-256 |
|---|---|---:|---|---:|---|---|
| <https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSURCodes2013-Past-Version.xlsx> | `2026-12-03T00:43:09+00:00` | 200 | Excel workbook | 180,735 | [NCHSURCodes2013-Past-Version.xlsx](evidence/NCHSURCodes2013-Past-Version.xlsx); [metadata](evidence/NCHSURCodes2013-Past-Version.xlsx.json) | `6a6bb9a4ccfcd195b1cb985343b4d1fa513cac5e33cd1b8f0fac20a3de8143f4` |
| <https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSUR2023_3156.csv> | `2026-12-03T00:43:10+00:00` | 200 | CSV | 160,645 | [NCHSUR2023_3156.csv](evidence/NCHSUR2023_3156.csv); [metadata](evidence/NCHSUR2023_3156.csv.json) | `d5daafc8b6485f1171d1e7855cab294b671632118cd89cc4cf8d488d35a2099f` |

The [2013 workbook][xlsx] has one worksheet, `NCHSURCodes2013`, with nine populated columns. It includes the county identifier, state, county name, Core Based Statistical Area title, two 2012 populations and three scheme editions. The `FIPS code` for Autauga County, Alabama is stored as the numeric cell `1001`. In the [2023 CSV][csv], the corresponding fields are the unpadded text `1` and `1`. They are not a single fixed-width identifier. The CSV has eight fields: `STFIPS`, `CTYFIPS`, `ST_ABBREV`, `CTYNAME`, `CBSATITLE`, `CBSAPOP`, `CTYPOP` and `CODE2023`. No code has been padded, split, joined or replaced in the files.

| Source column | Records | Code 1 | Code 2 | Code 3 | Code 4 | Code 5 | Code 6 |
|---|---:|---:|---:|---:|---:|---:|---:|
| [2013 workbook][xlsx]: `2013 code` | 3,149 | 68 | 368 | 373 | 358 | 641 | 1,341 |
| [2023 CSV][csv]: `CODE2023` | 3,156 | 68 | 370 | 400 | 356 | 659 | 1,303 |

- **County coverage.** The [2013 workbook][xlsx] has 3,149 unique `FIPS code` values. The [2023 CSV][csv] has 3,156 unique pairs of `STFIPS` and `CTYFIPS`. Each file contains all 50 state abbreviations and `DC`, and no other jurisdiction. The eight Connecticut counties in the workbook are also in the CSV alongside nine Connecticut planning regions. Do not interpret the difference of seven national rows as a net gain of seven non-overlapping counties.
- **Published markers.** In the [2013 workbook][xlsx], all 2006 codes are present. Six `1990-based code` cells hold `.`. There are 1,341 blank `CBSA title` cells, 1,341 literal periods in `CBSA 2012 pop`, and four periods in `County 2012 pop`. In the [2023 CSV][csv], 1,303 `CBSATITLE`, 1,312 `CBSAPOP` and 12 `CTYPOP` cells are empty. None of the empty population cells implies that a class is absent. No marker was filled or recoded.

Run `python3 access_test/row_07/validate_files.py` for the [offline file checks](validate_files.py). To repeat one data request after reviewing the current source policy, use `python3 access_test/row_07/probe_approved_files.py YEAR DIRECTORY` with `2013` or `2023` and a new directory containing fresh page, robots and HEAD checks from `probe_file_links.py`. Review any changed policy reply before making a data request. No collector or annual assignment is part of this test.

## Citation and release information

Cite the agency, classification edition, file and address. These are SubstanceNet citations, not verified CDC-required wording:

- National Center for Health Statistics, Centers for Disease Control and Prevention. *2013 NCHS Urban-Rural Classification Scheme for Counties.* [NCHSURCodes2013-Past-Version.xlsx][xlsx]. Retrieved 2026-12-03.
- National Center for Health Statistics, Centers for Disease Control and Prevention. *2023 NCHS Urban-Rural Classification Scheme for Counties.* [NCHSUR2023_3156.csv][csv]. Retrieved 2026-12-03.

The [workbook][xlsx] records `2014-06-18T18:36:59Z` as its creation timestamp. The [2013 file header](evidence/NCHSURCodes2013-Past-Version.xlsx.json) gives `Last-Modified: Thu, 24 Sep 2026 14:57:32 GMT`. The [2023 file header](evidence/NCHSUR2023_3156.csv.json) gives `Last-Modified: Tue, 22 Sep 2026 13:13:00 GMT`. Neither a timestamp nor an edition year establishes the date the public could first obtain that edition.

The [catalog description][cdc-query] points to the [2013 methodology report][report13]. The [report request](requests/methodology-2013.json) returned 426 bytes of HTML, HTTP 403, at `2026-12-03T00:44:21+00:00`. No report was read. The [earlier checks](#file-and-page-checks-under-q-004) give the UTC times and denial replies for the classification and reuse pages. If selected, recheck the official documentation for publication dates, method changes and citation wording when accessible. No manual copy is needed under [Q-008](../../QUESTIONS.md#q-008-ruled).

## File and page checks under Q-004

The [file probe](probe_file_links.py) used the User-Agent in [Q-002](../../QUESTIONS.md#q-002-ruled). For each host it read the robots reply before requesting any other path. It did not follow redirects or send credentials. The two data addresses received only HEAD. A file name does not prove a row count, code width, county vintage, or territorial coverage. The empty-body digest in a HEAD record is not a file hash.

| Address | Request and status | Retrieved (UTC) | Bytes | Evidence | SHA-256 of saved reply |
|---|---|---|---:|---|---|
| <https://www.cdc.gov/robots.txt> | GET 403 | `2026-12-03T00:06:39+00:00` | 379 | [Metadata](requests/q004-web-robots.json); [reply](evidence/q004-web-robots.txt) | `5cad13cb251983a80006cfbf7e90b36282634af4bd7db90aed3e4f426ab1ac0c` |
| <https://ftp.cdc.gov/robots.txt> | GET 200 | `2026-12-03T00:06:39+00:00` | 52 | [Metadata](requests/q004-file-robots.json); [reply](evidence/q004-file-robots.txt) | `809e99b16b50d12d34452e9f91f5a8658153afb712e3f64f1e0eb86397b2b026` |
| <https://www.cdc.gov/other/agencymaterials.html> | GET 403 | `2026-12-03T00:06:45+00:00` | 399 | [Metadata](requests/q004-reuse.json); [reply](evidence/q004-reuse.txt) | `9311e2b4db267b3861a53ac1c1dafd8963a26bc9c0526fe6c380db52e036f6f6` |
| <https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html> | GET 403 | `2026-12-03T00:06:46+00:00` | 430 | [Metadata](requests/q004-classification.json); [reply](evidence/q004-classification.txt) | `2450e9a50ea7c696b7545a2bcf4eb6a5185dba0e485a684247e46c16908d733d` |
| <https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSUR2023_3156.csv> | HEAD 200 | `2026-12-03T00:06:47+00:00` | 160,645 advertised | [Metadata](requests/q004-2023.json) | No body requested |
| <https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSURCodes2013-Past-Version.xlsx> | HEAD 200 | `2026-12-03T00:06:48+00:00` | 180,735 advertised | [Metadata](requests/q004-2013.json) | No body requested |

To repeat, run `python3 access_test/row_07/probe_file_links.py web-robots DIRECTORY` with a new directory. Use `file-robots` with the same directory. Read the replies before using `reuse`, `classification`, `2023`, or `2013` with that directory. Do not treat a successful HEAD as a passing data test.

## What the catalog establishes

The [CDC metadata search][cdc-query] returned seven records. Two distinguish the classification from the health measures:

- **Provisional COVID-19 Deaths by Week and Urbanicity**, `hkhc-f7hg`, names large central metro, large fringe metro, medium metro and small metro as metropolitan. It names micropolitan and non-core as nonmetropolitan. These are class names, not a verified numeric codebook. The description refers to the 2013 scheme.
- **Provisional Drug Overdose Deaths by Urban/Rural Classification Scheme for 12 month-ending December 2018-December 2020**, `dtm2-meqi`, describes “National provisional drug overdose deaths by month and 2013 NCHS Urban–Rural Classification Scheme for Counties.” It cites the [2013 report][report13]. This confirms the candidate note about overdose reporting. A national death count by class cannot identify which class a county belongs to.

The other five [catalog matches][cdc-query] describe provisional COVID-19 deaths by county (`kn79-hsxy`, `k8wy-p9cg`, `dnhi-s2bf`), provisional county-level overdose deaths (`gb4e-yj24`), and potentially excess deaths from five leading causes (`vdpk-qzpr`). The description for `k8wy-p9cg` links to the [earlier classification page][old]. No health table was queried for county values.

## Route search

| Official metadata or directory request | Finding |
|---|---|
| [CDC catalog: “Classification Scheme for Counties”][cdc-query] ([reply](requests/catalog-scheme.json)) | Seven titles, all outcome products. No standalone county assignment file identified. |
| [CDC catalog: “Urban-Rural Classification Scheme”][broad] and [“2023 NCHS”][recent] ([first reply](requests/catalog-classification.json), [second reply](requests/catalog-2023.json)) | The broader searches returned 66 and 70 records, respectively. No title identified the 2023 county assignment file. These searches do not prove that no 2023 edition exists. |
| [HHS catalog: “Classification Scheme for Counties”][hhs-query] ([reply](requests/hhs-scheme.json)) | Four titles, all outcome products. No distinct scheme file or license identified. |
| [CDC Content Services API documentation][api-doc] and [media title search][media] ([reply](requests/syndication-scheme.json)) | No matching media titles. No syndicated content was requested. |
| [CDC GIS home](requests/gis-home.json) and [GIS services directory](requests/gis-directory.json) | The home page redirected to the Agency for Toxic Substances and Disease Registry's application portfolio. The services directory returned HTTP 404. Neither supplied a classification file link. |
| [National Center for Health Statistics news index](requests/nchs-news-home.json) and [title search](requests/nchs-news.json) | Both returned HTTP 301. The index redirects to the CDC website, which returned no usable robots file. Neither redirect was followed. |

The [probe](probe.py) requests only named policies and documentation. [resources.json](resources.json) gives the addresses. A name in that file is not evidence of a GET; each actual GET has its own metadata file, such as the [GIS directory reply](requests/gis-directory.json). To repeat a search, run `python3 access_test/row_07/probe.py --run-directory /tmp/urban-rural-review catalog-robots` with a new directory. Inspect the reply. Use the same directory and `catalog-scheme` for the metadata search if permitted. A new catalog search does not authorize a file download.

## Robots replies

These replies are from the first inspection. Under the then-current [Q-001](../../QUESTIONS.md#q-001-ruled), three HTTP 403 replies stopped further requests to those hosts. [Q-002](../../QUESTIONS.md#q-002-ruled) replaced that rule. The three bodies are denial notices, not policy text. Each row links to the exact request and the unchanged body.

| Address | HTTP | Retrieved (UTC) | Saved reply | SHA-256 |
|---|---:|---|---|---|
| <https://data.cdc.gov/robots.txt> | 200 | `2026-12-02T22:40:47+00:00` | [catalog-robots.txt](evidence/catalog-robots.txt) | `934839c9662d4a494493659112786f936b7b342af35f3f7036977aa79c41803e` |
| <https://ftp.cdc.gov/robots.txt> | 200 | `2026-12-02T22:40:27+00:00` | [files-robots.txt](evidence/files-robots.txt) | `809e99b16b50d12d34452e9f91f5a8658153afb712e3f64f1e0eb86397b2b026` |
| <https://gis.cdc.gov/robots.txt> | 404 | `2026-12-02T22:41:38+00:00` | [gis-robots.html](evidence/gis-robots.html) | `90b2d35cd5e08370ed20db81197dd9da1a4dbb421f71293fd5733ea49eb7b3e1` |
| <https://healthdata.gov/robots.txt> | 200 | `2026-12-02T22:42:22+00:00` | [hhs-robots.txt](evidence/hhs-robots.txt) | `89abbe87b9ce8754a6cc60266c07569fe2a108aadf0be29af6fbcd90ee31c8e0` |
| <https://blogs.cdc.gov/robots.txt> | 200 | `2026-12-02T22:42:54+00:00` | [nchs-news-robots.txt](evidence/nchs-news-robots.txt) | `da7b3ff7776c941495e229ed565e112aca6d82423a4f8da99abbef5621f2efc1` |
| <https://stacks.cdc.gov/robots.txt> | 403 | `2026-12-02T22:40:48+00:00` | [stacks-robots.html](evidence/stacks-robots.html) | `6c650d7d97644392a737f75a75a800a0e08e500d55923ab2118e19eb47f7b0b7` |
| <https://tools.cdc.gov/robots.txt> | 200 | `2026-12-02T22:42:54+00:00` | [syndication-robots.txt](evidence/syndication-robots.txt) | `b6bf785b2227da54d5d2df43c1888ef367009c949d7c07970758a28512a9c8e2` |
| <https://www.cdc.gov/robots.txt> | 403 | `2026-12-02T22:40:27+00:00` | [web-robots.html](evidence/web-robots.html) | `aff4860b7e43d7c8cdf81e4029f1313c14834e383858db8d9ceb7cfed0d78c93` |
| <https://wonder.cdc.gov/robots.txt> | 403 | `2026-12-02T22:40:47+00:00` | [wonder-robots.html](evidence/wonder-robots.html) | `5af29da4167af46bf2325ce60e701394ebeff52124e7b81906948a557f4b006f` |

[cdc-query]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22Classification+Scheme+for+Counties%22&limit=100
[hhs-query]: https://healthdata.gov/api/catalog/v1?search_context=healthdata.gov&q=%22Classification+Scheme+for+Counties%22&limit=100
[media]: https://tools.cdc.gov/api/v2/resources/media?name=Urban-Rural+Classification&max=5
[api-doc]: https://tools.cdc.gov/api/docs/info.aspx
[broad]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%22Urban-Rural+Classification+Scheme%22&limit=100
[recent]: https://data.cdc.gov/api/catalog/v1?search_context=data.cdc.gov&q=%222023+NCHS%22&limit=100
[product]: https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html
[web-robots]: https://www.cdc.gov/robots.txt
[stacks-robots]: https://stacks.cdc.gov/robots.txt
[wonder-robots]: https://wonder.cdc.gov/robots.txt
[files-robots]: https://ftp.cdc.gov/robots.txt
[data-robots]: https://data.cdc.gov/robots.txt
[hhs-robots]: https://healthdata.gov/robots.txt
[policies]: https://www.cdc.gov/other/policies.html
[materials]: https://www.cdc.gov/other/agencymaterials.html
[old]: https://www.cdc.gov/nchs/data_access/urban_rural.htm
[report13]: https://www.cdc.gov/nchs/data/series/sr_02/sr02_166.pdf
[csv]: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSUR2023_3156.csv
[xlsx]: https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/NCHSURCodes2013-Past-Version.xlsx
